package fresh

import (
	"cmp"
	"iter"
	"maps"
	"math"
	"slices"
	"sync"
	"sync/atomic"

	"github.com/sHyanorn/recserve/internal/vec"
)

// ranking holds counts above 0 by ID and keeps the IDs in the order top
// gives them: by count, highest first, then by ID. The IDs of one count
// form a block, ascending, and the blocks go by count, highest first, so
// a count that rises or falls by one moves its ID to the next block. It is
// the stream summary of Space-Saving (Metwally et al., ICDT 2005) with
// exact counts, decrements and the IDs of a block in order.
type ranking struct {
	count  map[int32]int32
	blocks []block

	appendTies bool // test only: the broken variant that keeps a block's IDs in arrival order
}

type block struct {
	n   int32
	ids []int32
}

// add adds d, 1 or -1, to id's count; the caller takes away only what it
// added, so a count never falls below 0.
func (r *ranking) add(id, d int32) {
	c := r.count[id]
	if c > 0 {
		r.take(c, id)
	}
	if c += d; c == 0 {
		delete(r.count, id)
		return
	}
	if r.count == nil {
		r.count = map[int32]int32{}
	}
	r.count[id] = c
	r.put(c, id)
}

// find returns the index of the block of count n, or where it would go.
func (r *ranking) find(n int32) (int, bool) {
	return slices.BinarySearchFunc(r.blocks, n, func(b block, n int32) int { return cmp.Compare(n, b.n) })
}

func (r *ranking) take(n, id int32) {
	i, _ := r.find(n)
	b := &r.blocks[i]
	j, _ := slices.BinarySearch(b.ids, id)
	if r.appendTies {
		j = slices.Index(b.ids, id)
	}
	if b.ids = slices.Delete(b.ids, j, j+1); len(b.ids) == 0 {
		r.blocks = slices.Delete(r.blocks, i, i+1)
	}
}

func (r *ranking) put(n, id int32) {
	i, ok := r.find(n)
	if !ok {
		r.blocks = slices.Insert(r.blocks, i, block{n: n})
	}
	b := &r.blocks[i]
	if r.appendTies {
		b.ids = append(b.ids, id)
		return
	}
	j, _ := slices.BinarySearch(b.ids, id)
	b.ids = slices.Insert(b.ids, j, id)
}

// top returns the at most n IDs ranked first, leaving out those in skip.
func (r *ranking) top(n int, skip map[int32]int32) []int32 {
	out := make([]int32, 0, min(n, len(r.count)))
	for _, b := range r.blocks {
		for _, id := range b.ids {
			if len(out) == n {
				return out
			}
			if _, ok := skip[id]; !ok {
				out = append(out, id)
			}
		}
	}
	return out
}

// CountWindow counts the events in [ts - w, ts), which the first Popular or
// BestSellers would do, and those in [ts - first, ts), which the first
// NewCustomerSellers would do, unless a read has counted a window. It counts a
// hundredth of the span more at a time, so that an event taken meanwhile waits
// for one of them and not for all.
func (s *State) CountWindow(ts, w, first int64) {
	if s.live == nil || s.live.moved.Load()+s.live.rebuilt.Load() > 0 {
		return
	}
	const parts = 100
	for i := range int64(parts) {
		s.Popular(ts, w*(i+1)/parts, 0)
		s.NewCustomerSellers(ts, first*(i+1)/parts, 0)
	}
}

// rank makes a state made by New what one made by NewLive with the same events
// is. Each item's pairs are counted and sorted once, which for a state of many
// events takes a fraction of the time of adding them to its ranking one by one.
func (s *State) rank() {
	s.live = &live{rows: make([]ranking, len(s.pairs))}
	for i, pairs := range s.pairs {
		if len(pairs) == 0 {
			continue
		}
		r := &s.live.rows[i]
		r.count = map[int32]int32{}
		for p := range pairs.between(math.MinInt64, math.MaxInt64) {
			r.count[p.item]++
		}
		for _, id := range slices.Sorted(maps.Keys(r.count)) {
			r.put(r.count[id], id)
		}
	}
}

// live is what a state made by NewLive keeps besides the events: each
// item's ranking over all its pairs, and two rankings of the events in a
// window, by events and by users, which a popular read moves to its own window:
// one for Popular and BestSellers and one for NewCustomerSellers.
type live struct {
	rows []ranking

	mu      sync.Mutex // guards the windows during reads; Add holds the state's write lock
	windows [2]window

	ranked, counted, moved, rebuilt atomic.Uint64

	noTail    bool // test only: the broken variant that keeps the pairs at ts or later in a row
	noHead    bool // test only: the broken variant that keeps the pairs before ts less the retention in a row
	keepGone  bool // test only: the broken variant that leaves the events a state forgets in the window
	skipLate  bool // test only: the broken variant that leaves an event added inside the window out of it
	shortWalk bool // test only: the broken variant that walks only a row's first n IDs before leaving out later pairs
}

// window ranks the items of the events in [from, to) by the number of events
// and by the number of users with one.
type window struct {
	from, to      int64
	events, users ranking
	bought        map[purchase]int32 // a user's events on an item, above 0

	everyEvent bool // test only: the broken variant that counts each event as a user
}

// add adds d, 1 or -1, of the event e.
func (w *window) add(e stamped, d int32) {
	w.events.add(e.item, d)
	k := purchase{e.user, e.item}
	n := w.bought[k] + d
	if n == 0 {
		delete(w.bought, k)
	} else {
		if w.bought == nil {
			w.bought = map[purchase]int32{}
		}
		w.bought[k] = n
	}
	if n == max(d, 0) || w.everyEvent { // the user's first event on it comes, or their last one goes
		w.users.add(e.item, d)
	}
}

// add adds e to the rankings of the windows that it is inside; the state's
// write lock is held, and State.pair adds its pairs to the rows.
func (l *live) add(e Event) {
	for k := range l.windows {
		if win := &l.windows[k]; win.from <= e.TS && e.TS < win.to && !l.skipLate {
			win.add(stamped{e.TS, e.Item, e.User}, 1)
		}
	}
}

// forget takes events, which the state drops, out of the windows' rankings.
func (l *live) forget(events iter.Seq[stamped]) {
	l.mu.Lock()
	defer l.mu.Unlock()
	for e := range events {
		for k := range l.windows {
			if win := &l.windows[k]; win.from <= e.ts && e.ts < win.to && !l.keepGone {
				win.add(e, -1)
			}
		}
	}
}

// best returns the at most n items with the most events in [from, to), or if
// users with the most users, ties to the lower ID. It moves the rankings of win
// there, event by event, or rebuilds them from the window's events when
// that is fewer events to visit.
func (l *live) best(win *window, events series, from, to int64, n int, users bool) []int32 {
	l.mu.Lock()
	defer l.mu.Unlock()
	lo, hi, a, b := events.before(from), events.before(to), events.before(win.from), events.before(win.to)
	if moves := max(a-lo, lo-a) + max(b-hi, hi-b); moves > hi-lo {
		l.rebuilt.Add(1)
		*win = window{events: ranking{appendTies: win.events.appendTies}, everyEvent: win.everyEvent}
		for e := range events.between(from, to) {
			win.add(e, 1)
		}
	} else {
		l.moved.Add(1)
		// An event enters or leaves the window only between the two lower
		// bounds or between the two upper ones; min(win.from, from) <= min(win.to, to).
		r1, r2 := [2]int64{min(win.from, from), max(win.from, from)}, [2]int64{min(win.to, to), max(win.to, to)}
		if r2[0] < r1[1] {
			r1, r2 = [2]int64{r1[0], max(r1[1], r2[1])}, [2]int64{}
		}
		for _, r := range [][2]int64{r1, r2} {
			for e := range events.between(r[0], r[1]) {
				in, was := from <= e.ts && e.ts < to, win.from <= e.ts && e.ts < win.to
				if in && !was {
					win.add(e, 1)
				} else if was && !in {
					win.add(e, -1)
				}
			}
		}
	}
	win.from, win.to = from, to
	if users {
		return win.users.top(n, nil)
	}
	return win.events.top(n, nil)
}

// row returns what Row does from item's ranking less the pairs at ts or later
// and those before from. It is false when those outnumber the pairs the read
// takes, and the caller counts as New's state does.
func (l *live) row(item int32, pairs series, from, ts int64, n int) ([]vec.Hit, bool) {
	earlier, taken := pairs.before(from), pairs.before(ts)
	later := pairs.before(math.MaxInt64) - taken
	taken -= earlier
	if l.noTail {
		later = 0
	}
	if l.noHead {
		earlier = 0
	}
	if later+earlier > taken {
		l.counted.Add(1)
		return nil, false
	}
	l.ranked.Add(1)
	r := &l.rows[item]
	sub := make(map[int32]int32, later+earlier)
	if later > 0 {
		for p := range pairs.between(ts, math.MaxInt64) {
			sub[p.item]++
		}
	}
	if earlier > 0 {
		for p := range pairs.between(math.MinInt64, from) {
			sub[p.item]++
		}
	}
	// The IDs without later pairs keep their counts and their order, so
	// any of them after the first n is behind n others.
	out := r.top(n, sub)
	if l.shortWalk {
		out = slices.DeleteFunc(r.top(n, nil), func(id int32) bool { _, ok := sub[id]; return ok })
	}
	row := make([]vec.Hit, 0, len(out)+len(sub))
	for _, id := range out {
		row = append(row, vec.Hit{ID: id, Score: float64(r.count[id])})
	}
	for id, d := range sub {
		if c := r.count[id] - d; c > 0 {
			row = append(row, vec.Hit{ID: id, Score: float64(c)})
		}
	}
	if len(sub) > 0 {
		slices.SortFunc(row, func(a, b vec.Hit) int { return cmp.Or(cmp.Compare(b.Score, a.Score), cmp.Compare(a.ID, b.ID)) })
	}
	return row[:min(n, len(row))], true
}
