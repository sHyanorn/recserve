package fresh

import (
	"cmp"
	"maps"
	"math"
	"slices"
	"strings"
	"sync"
	"time"

	"github.com/sHyanorn/recserve/internal/history"
)

// Feed keeps every event a gateway takes, by user, and the states built
// from them in the internal IDs of the bundles in use (D062). With a
// retention R it pairs an event only with events at most R before it, and
// each time the newest event taken has moved on by R/8 it drops the events
// more than 2R before it, so that an event up to R late still finds its
// pairs, and its states drop those more than R before it, which no read at
// that time takes (D081). It keeps each item's first event time whatever
// the retention, and gives it to each state it builds. It is safe for
// concurrent use.
type Feed struct {
	mu        sync.Mutex
	users     map[string]*user
	items     map[string]string // each raw item ID once, shared by its events
	first     map[string]int64  // each raw item ID's first event time taken; drop keeps it
	states    map[string]*held  // by the SHA-256 of a bundle's items.ids
	scan      bool              // states made by New, not NewLive
	retention int64             // ms; 0 keeps every event
	numbered  uint32            // the users numbered so far
	copies    uint32            // the calls to histories
	newest    int64             // the newest event time taken
	swept     int64             // the newest event time when events were last dropped
	piece     int               // the most changes that catchUp makes under the lock

	repeat   bool // test only: the broken variant that keeps an event taken again
	noRepair bool // test only: the broken variant that leaves the pairs of the events after a late one
	allAges  bool // test only: the broken variant that pairs an event with those more than the retention before it
}

// user is a user's number in the states and their events, by time, then event
// ID.
type user struct {
	n    uint32
	made uint32 // Feed.copies when evs became a list that no copy of histories shares
	evs  []kept
}

// kept is an event as a feed keeps it.
type kept struct {
	ts   int64
	id   uint64
	item string
}

func order(a, b kept) int { return cmp.Or(cmp.Compare(a.ts, b.ts), cmp.Compare(a.id, b.id)) }

// held is a state and the number of its holders.
type held struct {
	state   *State // nil until it is built
	lookup  func(raw string) (int32, bool)
	refs    int
	pending change        // not made in the state yet
	behind  int           // the changes that came while the state was built, and are left to State
	done    bool          // the state holds every event kept
	built   chan struct{} // closed when done is set, or the build has panicked
}

// change is what events taken change in a state: the events to add, the
// repairs to make after them, and then, if drop, the time before which the
// state forgets. Two changes in a row are one with the events and the repairs
// of both and the later time.
type change struct {
	events  []Event
	repairs []repair
	drop    bool
	oldest  int64
}

func (c *change) size() int { return len(c.events) + len(c.repairs) }

// apply makes the pending changes in the state until h.behind of them are left,
// those that came first before the others.
func (h *held) apply() {
	p := &h.pending
	n := min(p.size()-h.behind, len(p.events))
	if n > 0 {
		h.state.Add(p.events[:n]...)
		p.events = p.events[n:]
	}
	// After all the events: a repair can change the pairs of one of them.
	n = p.size() - h.behind
	for _, r := range p.repairs[:n] {
		h.state.Repair(r.item, r.user, r.ts, r.gone, r.come)
	}
	p.repairs = p.repairs[n:]
	if p.size() == 0 {
		if p.drop {
			h.state.forget(p.oldest)
		}
		h.pending = change{}
	}
}

// NewFeed returns a feed without events whose states are made by NewLive,
// with a retention, 0 for none.
func NewFeed(retention time.Duration) *Feed {
	return &Feed{users: map[string]*user{}, items: map[string]string{}, first: map[string]int64{}, states: map[string]*held{}, retention: retention.Milliseconds(), piece: catchUpPiece}
}

// NewScanFeed returns a feed without events whose states are made by New,
// so each read counts and sorts: the gateway's -stream-scan (D069).
func NewScanFeed(retention time.Duration) *Feed {
	f := NewFeed(retention)
	f.scan = true
	return f
}

// repair is a change to the pairs of an event a state holds, as
// State.Repair makes it.
type repair struct {
	item       int32
	user       uint32
	ts         int64
	gone, come []int32
}

// Add takes events. One taken before is skipped, as the history store
// skips it. Each other one is kept and added to every state held, paired
// with the items of its user's at most PairSpan latest events before it among
// those taken so far, by time, then event ID. One taken after later events of
// its user changes the pairs of the next PairSpan of them, and each state held
// repairs them, so that it stays the state built from the events kept (D079). It returns the numbers of
// events added and skipped.
func (f *Feed) Add(events ...history.Event) (added, skipped int) {
	f.mu.Lock()
	defer f.mu.Unlock()
	for _, e := range events {
		u := f.users[e.User]
		if u == nil {
			// A key of its own: the event's strings may share a larger one.
			f.numbered++
			u = &user{n: f.numbered, made: f.copies}
			f.users[strings.Clone(e.User)] = u
		}
		k := kept{ts: e.TS, id: e.ID}
		i, found := slices.BinarySearchFunc(u.evs, k, order)
		if found && !f.repeat {
			skipped++
			continue
		}
		if k.item = f.items[e.Item]; k.item == "" {
			k.item = strings.Clone(e.Item)
			f.items[k.item] = k.item
		}
		if i < len(u.evs) && u.made != f.copies {
			// A build may be reading the list: without room in it, Insert makes a new one.
			u.evs, u.made = slices.Clip(u.evs), f.copies
		}
		u.evs = slices.Insert(u.evs, i, k)
		if t, ok := f.first[k.item]; !ok || k.ts < t {
			f.first[k.item] = k.ts
		}
		added++
		f.newest = max(f.newest, k.ts)
		for _, h := range f.states {
			if se, ok := f.paired(*u, i, h.lookup); ok {
				h.pending.events = append(h.pending.events, se)
			}
			if i+1 < len(u.evs) && !f.noRepair {
				h.pending.repairs = f.repaired(h.pending.repairs, *u, i, h.lookup)
			}
		}
	}
	if f.retention > 0 && f.newest-f.swept >= max(f.retention/8, 1) {
		f.drop()
	}
	for _, h := range f.states {
		if h.state != nil {
			h.apply()
		}
	}
	return added, skipped
}

// drop takes away the events more than twice the retention before the
// newest, the users left with none and the items no event names, and the
// states' events and pairs more than the retention before it.
func (f *Feed) drop() {
	f.swept = f.newest
	oldest := f.newest - 2*f.retention
	f.items = map[string]string{}
	for name, u := range f.users {
		k, _ := slices.BinarySearchFunc(u.evs, kept{ts: oldest}, order)
		if k == len(u.evs) {
			delete(f.users, name)
			continue
		}
		if k > 0 {
			u.evs = slices.Clone(u.evs[k:])
		}
		for _, e := range u.evs {
			f.items[e.item] = e.item
		}
	}
	for _, h := range f.states {
		h.pending.drop, h.pending.oldest = true, f.forgotten()
	}
}

// forgotten returns the time before which the states have dropped events
// and pairs.
func (f *Feed) forgotten() int64 {
	if f.retention > 0 {
		return f.swept - f.retention
	}
	return math.MinInt64
}

// repaired appends to rs the repairs, in a state that lookup serves, of the
// at most PairSpan events after u's event i, which has just been inserted, that are
// at most the retention after it: each now has event i among the PairSpan events
// before it, in place of the earliest of them if that one is within the
// retention.
func (f *Feed) repaired(rs []repair, u user, i int, lookup func(raw string) (int32, bool)) []repair {
	evs := u.evs
	for q := i + 1; q < len(evs) && q <= i+PairSpan; q++ {
		if evs[q].ts < f.forgotten() {
			continue // its pairs are dropped
		}
		from := f.from(evs[q].ts)
		if evs[i].ts < from {
			break // too old to pair with evs[q] and those after it
		}
		item, ok := lookup(evs[q].item)
		if !ok {
			continue
		}
		r := repair{item: item, user: u.n, ts: evs[q].ts}
		if j := q - PairSpan - 1; j >= 0 && evs[j].ts >= from {
			if id, ok := lookup(evs[j].item); ok {
				r.gone = []int32{id}
			}
		}
		if id, ok := lookup(evs[i].item); ok {
			r.come = []int32{id}
		}
		rs = append(rs, r)
	}
	return rs
}

// paired returns u's event i as a state takes it, with the items of the at most
// PairSpan events that precede it in evs, at most the retention before it: the
// event that Events gives for a history holding evs. It is false if lookup does
// not know the event's item.
func (f *Feed) paired(u user, i int, lookup func(raw string) (int32, bool)) (Event, bool) {
	evs := u.evs
	item, ok := lookup(evs[i].item)
	if !ok {
		return Event{}, false
	}
	first, _ := slices.BinarySearchFunc(evs, kept{ts: f.from(evs[i].ts)}, order)
	earlier := evs[max(first, i-PairSpan):i]
	e := Event{Item: item, User: u.n, TS: evs[i].ts, Prev: make([]int32, 0, len(earlier))}
	for _, p := range earlier {
		if id, ok := lookup(p.item); ok {
			e.Prev = append(e.Prev, id)
		}
	}
	return e, true
}

// Retention returns the feed's retention, 0 for none.
func (f *Feed) Retention() time.Duration { return time.Duration(f.retention) * time.Millisecond }

// from returns the earliest time of an event that one at ts pairs with.
func (f *Feed) from(ts int64) int64 {
	if f.retention > 0 && !f.allAges {
		return ts - f.retention
	}
	return math.MinInt64
}

// State returns the state for the bundles whose items.ids have the SHA-256
// key, in the internal IDs 1 to items that lookup gives, and the function
// that releases it. A state that is not held is built from every event
// kept, each paired as Events pairs it, and each item's first event time
// taken; the feed adds every event it takes later to each state until its
// last holder releases it. Events are taken while a state is built, and reach
// it before State returns (D175).
func (f *Feed) State(key string, items int, lookup func(raw string) (int32, bool)) (*State, func()) {
	f.mu.Lock()
	h := f.states[key]
	if h != nil {
		h.refs++
		f.mu.Unlock()
		<-h.built
		if !h.done {
			return f.State(key, items, lookup)
		}
	} else {
		h = &held{lookup: lookup, refs: 1, built: make(chan struct{})}
		f.states[key] = h
		users, first, oldest := f.histories(), maps.Clone(f.first), f.forgotten()
		f.mu.Unlock()
		defer func() {
			if !h.done { // the build panicked: the next to ask builds anew
				f.mu.Lock()
				defer f.mu.Unlock()
				delete(f.states, key)
				close(h.built)
			}
		}()
		s := f.build(items, lookup, users, first, oldest)
		for !h.done {
			f.catchUp(h, s)
		}
	}
	var once sync.Once
	return h.state, func() {
		once.Do(func() {
			f.mu.Lock()
			defer f.mu.Unlock()
			if h.refs--; h.refs == 0 && f.states[key] == h {
				delete(f.states, key)
			}
		})
	}
}

// catchUpPiece is a feed's piece: the changes that 1,000 events make, the most a
// request to /v1/events may hold, if each of them comes late, so that an event
// waits no longer for a piece than for such a request.
const catchUpPiece = 1000 * (1 + PairSpan)

// catchUp makes the next piece of the changes that came while s, the state of
// h, was built. From the first on, Add makes as many as it brings, so their
// number only falls, however fast events come.
func (f *Feed) catchUp(h *held, s *State) {
	f.mu.Lock()
	defer f.mu.Unlock()
	if h.state == nil {
		h.state, h.behind = s, h.pending.size()
	}
	h.behind = max(0, h.behind-f.piece)
	h.apply()
	if h.behind == 0 {
		h.done = true
		close(h.built)
	}
}

// histories returns the users as they are now. Their lists of events do not
// change: Add puts a later event behind a list's end, and before any other it
// copies the list, once a user until histories is called again.
func (f *Feed) histories() []user {
	f.copies++
	users := make([]user, 0, len(f.users))
	for _, u := range f.users {
		users = append(users, *u)
	}
	return users
}

// build returns a state of the users' events but for those before oldest,
// which the states held have dropped, and of the items' first event times.
func (f *Feed) build(items int, lookup func(raw string) (int32, bool), users []user, first map[string]int64, oldest int64) *State {
	s := New(items)
	s.retention = f.retention
	n := 0
	for _, u := range users {
		n += len(u.evs)
	}
	all := make([]Event, 0, n)
	for _, u := range users {
		for i := range u.evs {
			if u.evs[i].ts < oldest {
				continue
			}
			if e, ok := f.paired(u, i, lookup); ok {
				all = append(all, e)
			}
		}
	}
	// In time order every event goes to the end of the state's lists.
	slices.SortFunc(all, func(a, b Event) int { return cmp.Compare(a.TS, b.TS) })
	s.Add(all...)
	if !f.scan {
		s.rank()
	}
	for raw, t := range first {
		if id, ok := lookup(raw); ok {
			s.first[id] = min(s.first[id], t)
		}
	}
	return s
}

// Holds reports whether the feed keeps the user's event at ts with the
// event ID id.
func (f *Feed) Holds(user string, ts int64, id uint64) bool {
	f.mu.Lock()
	defer f.mu.Unlock()
	u := f.users[user]
	if u == nil {
		return false
	}
	_, found := slices.BinarySearchFunc(u.evs, kept{ts: ts, id: id}, order)
	return found
}

// Between returns the number of events kept with from < TS <= to.
func (f *Feed) Between(from, to int64) int {
	f.mu.Lock()
	users := f.histories()
	f.mu.Unlock()
	n := 0
	for _, u := range users {
		at := func(ts int64) int { // the first event at or after ts
			i, _ := slices.BinarySearchFunc(u.evs, kept{ts: ts}, order)
			return i
		}
		n += at(to+1) - at(from+1)
	}
	return n
}

// Len returns the number of events kept.
func (f *Feed) Len() int {
	f.mu.Lock()
	defer f.mu.Unlock()
	n := 0
	for _, u := range f.users {
		n += len(u.evs)
	}
	return n
}
