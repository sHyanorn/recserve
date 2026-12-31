// Package fresh keeps state from the event stream that a request reads at
// its own time: each item's events, the most popular items over a window, by
// events and by customers, and co-occurrence pairs made as events arrive (docs/DECISIONS.md D059),
// each with the user whose events they are (D420).
// Every read takes the request time ts and uses only events before it, as
// history.Store.Before does, so a state given every event of a data set
// answers a request as a state given only the events before it would. A
// state with a retention R reads only events and pairs from ts - R, as a
// history store with that retention does, but for an item's first event,
// whose time it keeps whatever its age (D081).
package fresh

import (
	"cmp"
	"context"
	"hash/fnv"
	"maps"
	"math"
	"slices"
	"sync"
	"sync/atomic"

	"github.com/sHyanorn/recserve/internal/dataset"
	"github.com/sHyanorn/recserve/internal/history"
	"github.com/sHyanorn/recserve/internal/vec"
)

// PairSpan is the number of a user's latest events an event is paired with.
const PairSpan = 5

// Event is an event as the state takes it, in internal item IDs: its item,
// its user, by a number that is the same for all of the user's events and no
// other user's, its time, and the items of the user's at most PairSpan latest
// events before it, those of its own time with a lower event ID included.
type Event struct {
	Item int32
	User uint32
	TS   int64
	Prev []int32
}

// stamped is an item at a time and a user: an event, or the partner of a pair
// of that user's events.
type stamped struct {
	ts   int64
	item int32
	user uint32
}

// State holds the events given to it. It is safe for concurrent use. An
// event given twice counts twice: removing repeated deliveries is the
// caller's.
type State struct {
	mu     sync.RWMutex
	times  [][]int64 // item i's event times, ascending
	first  []int64   // item i's first event time, math.MaxInt64 for none; kept by forget
	pairs  []series  // item i's pairs: each partner at the pair's time
	events series    // every event
	// popular is the last list of Popular or BestSellers, kept while no event
	// is added.
	popular atomic.Pointer[popularList]
	// live is nil in a state made by New, whose reads count and sort.
	live *live
	// retention is the span of a read in ms, 0 for no bound: a co-occurrence
	// row at ts takes pairs from ts - retention.
	// A feed sets it, and drops what no read at its newest time can see.
	retention int64
}

type popularList struct {
	lo, hi, n, least int // the window's events, from the lo-th to before the hi-th, and Best's n and least
	ids              []int32
}

// New returns an empty state for the internal IDs 1 to items.
func New(items int) *State {
	first := make([]int64, items+1)
	for i := range first {
		first[i] = math.MaxInt64
	}
	return &State{times: make([][]int64, items+1), first: first, pairs: make([]series, items+1)}
}

// NewLive returns an empty state whose reads equal those of New's, item
// by item. It also keeps each item's pairs ranked by count, and the events
// of the last popular window read ranked by count. A row is the first n of
// its item's ranking less the pairs at ts or later, or is counted as New's
// state counts it when those outnumber the pairs before ts. A popular read
// moves the window by the events that enter or leave it, or rebuilds it
// when that visits fewer events (D070).
func NewLive(items int) *State {
	s := New(items)
	s.live = &live{rows: make([]ranking, items+1)}
	return s
}

// Paths returns how many reads of a state made by NewLive took each path:
// rows from a ranking and rows counted, popular lists from a window moved
// and from a window rebuilt. A state made by New returns zeros.
func (s *State) Paths() (ranked, counted, moved, rebuilt uint64) {
	if s.live == nil {
		return 0, 0, 0, 0
	}
	return s.live.ranked.Load(), s.live.counted.Load(), s.live.moved.Load(), s.live.rebuilt.Load()
}

// Add adds events, in any order. An event pairs its item with each of its
// previous items other than itself, in the rows of both, at the event's
// time. A read that comes meanwhile waits for one event and not for all, and
// sees those added before it (D179).
func (s *State) Add(events ...Event) {
	for _, e := range events {
		s.add(e)
	}
}

func (s *State) add(e Event) {
	s.mu.Lock()
	defer s.mu.Unlock()
	i := before(s.times[e.Item], e.TS+1, itself)
	s.times[e.Item] = slices.Insert(s.times[e.Item], i, e.TS)
	s.first[e.Item] = min(s.first[e.Item], e.TS)
	s.events = s.events.insert(stamped{e.TS, e.Item, e.User})
	for _, p := range e.Prev {
		s.pair(e.Item, p, e.User, e.TS, 1)
	}
	if s.live != nil {
		s.live.add(e)
	}
	s.popular.Store(nil)
}

// Repair changes the pairs of the user's event of item at ts that the state took:
// one pair with each item in gone, which the state must hold, is taken
// away, and one with each item in come is added, as Add pairs them. A
// feed repairs a user's later events when one of theirs arrives late
// (D079).
func (s *State) Repair(item int32, user uint32, ts int64, gone, come []int32) {
	s.mu.Lock()
	defer s.mu.Unlock()
	for _, p := range gone {
		s.pair(item, p, user, ts, -1)
	}
	for _, p := range come {
		s.pair(item, p, user, ts, 1)
	}
}

// pair adds d, 1 or -1, pairs of the user's items a and b at ts, in the rows of
// both, unless a is b.
func (s *State) pair(a, b int32, user uint32, ts int64, d int32) {
	if a == b {
		return
	}
	if d > 0 {
		s.pairs[a] = s.pairs[a].insert(stamped{ts, b, user})
		s.pairs[b] = s.pairs[b].insert(stamped{ts, a, user})
	} else {
		s.pairs[a] = s.pairs[a].remove(stamped{ts, b, user})
		s.pairs[b] = s.pairs[b].remove(stamped{ts, a, user})
	}
	if s.live != nil {
		s.live.rows[a].add(b, d)
		s.live.rows[b].add(a, d)
	}
}

func itself(t int64) int64 { return t }

// before returns the number of elements of list with ts below t.
func before[T any](list []T, t int64, ts func(T) int64) int {
	i, _ := slices.BinarySearchFunc(list, t, func(e T, t int64) int {
		if ts(e) < t {
			return -1
		}
		return 1
	})
	return i
}

// forget drops the events and pairs before oldest, from the rankings too,
// and keeps each item's first event time.
func (s *State) forget(oldest int64) {
	s.mu.Lock()
	defer s.mu.Unlock()
	for i, t := range s.times {
		if k := before(t, oldest, itself); k > 0 {
			s.times[i] = slices.Clone(t[k:])
		}
	}
	for i, p := range s.pairs {
		if s.live != nil {
			for x := range p.between(math.MinInt64, oldest) {
				s.live.rows[i].add(x.item, -1)
			}
		}
		s.pairs[i] = p.since(oldest)
	}
	if s.live != nil {
		s.live.forget(s.events.between(math.MinInt64, oldest))
	}
	s.events = s.events.since(oldest)
	s.popular.Store(nil)
}

// from returns the time a read at ts starts from: ts less the retention,
// or the earliest time without one.
func (s *State) from(ts int64) int64 {
	if s.retention > 0 {
		return ts - s.retention
	}
	return math.MinInt64
}

// Recent is the number of an item's events in each of two spans, and the time
// of its first event, whatever the retention, math.MaxInt64 if it has none.
type Recent struct {
	Counts [2]int
	First  int64
}

// Recent returns each item's events in [from, to) for each from, and its
// first event, all at one moment: a read for each item could wait for an
// event each time while many are added (D179).
func (s *State) Recent(items []int32, from [2]int64, to int64) map[int32]Recent {
	s.mu.RLock()
	defer s.mu.RUnlock()
	out := make(map[int32]Recent, len(items))
	for _, i := range items {
		r, end := Recent{First: s.first[i]}, before(s.times[i], to, itself)
		for k, t := range from {
			r.Counts[k] = max(0, end-before(s.times[i], t, itself))
		}
		out[i] = r
	}
	return out
}

// Count returns the number of item's events in [from, to).
func (s *State) Count(item int32, from, to int64) int {
	return s.Recent([]int32{item}, [2]int64{from, from}, to)[item].Counts[0]
}

// First returns the time of item's first event before ts, whatever the
// retention, and false if it has none.
func (s *State) First(item int32, ts int64) (int64, bool) {
	if t := s.Recent([]int32{item}, [2]int64{ts, ts}, ts)[item].First; t < ts {
		return t, true
	}
	return 0, false
}

// Popular returns the at most n items with the most events in [ts - w, ts),
// at least one each, ties to the lower ID: what the ranker is trained on.
func (s *State) Popular(ts, w int64, n int) []int32 { return s.Best(ts, w, n, 0, nil) }

// BestSellers returns the at most n items on which the most users have events
// in [ts - w, ts), ties to the lower ID, so that one user adds at most one to
// an item however many events they send (D107).
func (s *State) BestSellers(ts, w int64, n int) []int32 { return s.Best(ts, w, n, 1, nil) }

// Best is BestSellers of the items with at least least users, or Popular if
// least is 0, of the items for which in is true, or of all if it is nil.
func (s *State) Best(ts, w int64, n, least int, in func(int32) bool) []int32 {
	s.mu.RLock()
	defer s.mu.RUnlock()
	if s.live != nil {
		return s.live.best(s.events, ts-w, ts, n, least, in)
	}
	lo, hi := s.events.before(ts-w), s.events.before(ts)
	if p := s.popular.Load(); in == nil && p != nil && p.lo == lo && p.hi == hi && p.n == n && p.least == least {
		return p.ids
	}
	counts, bought := map[int32]int{}, map[purchase]bool{}
	for e := range s.events.between(ts-w, ts) {
		if k := (purchase{e.user, e.item}); (in == nil || in(e.item)) && (least == 0 || !bought[k]) {
			bought[k] = true
			counts[e.item]++
		}
	}
	maps.DeleteFunc(counts, func(_ int32, c int) bool { return c < least })
	ids := top(counts, n)
	if in == nil {
		s.popular.Store(&popularList{lo, hi, n, least, ids})
	}
	return ids
}

// purchase is a user with an item they have events on.
type purchase struct {
	user uint32
	item int32
}

// Row returns the at most n items paired with item most often before ts,
// from ts less the retention, ties to the lower ID, each with the number of
// its pairs as its score.
func (s *State) Row(item int32, ts int64, n int) []vec.Hit {
	s.mu.RLock()
	defer s.mu.RUnlock()
	pairs := s.pairs[item]
	if s.live != nil {
		if row, ok := s.live.row(item, pairs, s.from(ts), ts, n); ok {
			return row
		}
	}
	counts := map[int32]int{}
	for p := range pairs.between(s.from(ts), ts) {
		counts[p.item]++
	}
	row := make([]vec.Hit, 0, min(n, len(counts)))
	for _, id := range top(counts, n) {
		row = append(row, vec.Hit{ID: id, Score: float64(counts[id])})
	}
	return row
}

// Behind returns those of items whose Row at ts is made of the events of at
// least n users, all read at one moment, as Recent's are.
func (s *State) Behind(items []int32, ts int64, n int) map[int32]bool {
	s.mu.RLock()
	defer s.mu.RUnlock()
	out := make(map[int32]bool, len(items))
	for _, i := range items {
		if _, done := out[i]; done {
			continue
		}
		var users []uint32
		for p := range s.pairs[i].between(s.from(ts), ts) {
			if slices.Contains(users, p.user) {
				continue
			}
			if users = append(users, p.user); len(users) == n {
				break
			}
		}
		out[i] = len(users) == n
	}
	return out
}

// top returns the at most n IDs with the highest counts, ties to the lower ID.
func top(counts map[int32]int, n int) []int32 {
	ids := make([]int32, 0, len(counts))
	for id := range counts {
		ids = append(ids, id)
	}
	slices.SortFunc(ids, func(a, b int32) int { return cmp.Or(cmp.Compare(counts[b], counts[a]), cmp.Compare(a, b)) })
	return ids[:min(n, len(ids))]
}

// Events returns rows as the state takes them, each with the items of the
// user's at most PairSpan latest events before it, by time, then event ID, as h
// reads them; h must hold the rows. Rows and previous items that lookup does not know are
// left out. A user's number is a hash of their ID, the same at each call; a
// feed numbers its users in turn.
func Events(ctx context.Context, h history.Store, lookup func(raw string) (int32, bool), rows []dataset.Row) ([]Event, error) {
	out := make([]Event, 0, len(rows))
	for _, r := range rows {
		item, ok := lookup(r.Item)
		if !ok {
			continue
		}
		earlier, _, err := h.Before(ctx, r.User, r.TS, 0)
		if err != nil {
			return nil, err
		}
		raw, _, err := h.Before(ctx, r.User, r.TS+1, 0) // and those at its time
		if err != nil {
			return nil, err
		}
		at := len(earlier) + max(0, slices.Index(raw[len(earlier):], r.Item))
		user := fnv.New32a()
		user.Write([]byte(r.User))
		e := Event{Item: item, User: user.Sum32(), TS: r.TS}
		for _, p := range raw[max(0, at-PairSpan):at] {
			if id, ok := lookup(p); ok {
				e.Prev = append(e.Prev, id)
			}
		}
		out = append(out, e)
	}
	return out, nil
}
