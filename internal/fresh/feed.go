package fresh

import (
	"cmp"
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
	newest    int64             // the newest event time taken
	swept     int64             // the newest event time when events were last dropped

	repeat   bool // test only: the broken variant that keeps an event taken again
	sameTime bool // test only: the broken variant that pairs an event with those at its time
	noRepair bool // test only: the broken variant that leaves the pairs of the events after a late one
	allAges  bool // test only: the broken variant that pairs an event with those more than the retention before it
}

// user is a user's number in the states and their events, by time, then event
// ID.
type user struct {
	n   uint32
	evs []kept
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
	state  *State
	lookup func(raw string) (int32, bool)
	refs   int
}

// NewFeed returns a feed without events whose states are made by NewLive,
// with a retention, 0 for none.
func NewFeed(retention time.Duration) *Feed {
	return &Feed{users: map[string]*user{}, items: map[string]string{}, first: map[string]int64{}, states: map[string]*held{}, retention: retention.Milliseconds()}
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
	ts         int64
	gone, come []int32
}

// Add takes events. One taken before is skipped, as the history store
// skips it. Each other one is kept and added to every state held, paired
// with the items of its user's at most PairSpan latest events before its
// time among those taken so far. One taken after later events of its user
// changes the pairs of those whose at most PairSpan latest events before
// their time it joins, and each state held repairs them, so that it stays
// the state built from the events kept (D079). It returns the numbers of
// events added and skipped.
func (f *Feed) Add(events ...history.Event) (added, skipped int) {
	f.mu.Lock()
	defer f.mu.Unlock()
	batches := make(map[*held][]Event, len(f.states))
	repairs := make(map[*held][]repair)
	for _, e := range events {
		u := f.users[e.User]
		if u == nil {
			// A key of its own: the event's strings may share a larger one.
			f.numbered++
			u = &user{n: f.numbered}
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
		u.evs = slices.Insert(u.evs, i, k)
		if t, ok := f.first[k.item]; !ok || k.ts < t {
			f.first[k.item] = k.ts
		}
		added++
		f.newest = max(f.newest, k.ts)
		for _, h := range f.states {
			if se, ok := f.paired(u, i, h.lookup); ok {
				batches[h] = append(batches[h], se)
			}
			if i+1 < len(u.evs) && !f.noRepair {
				repairs[h] = f.repaired(repairs[h], u.evs, i, h.lookup)
			}
		}
	}
	for h, b := range batches {
		h.state.Add(b...)
	}
	// After the events: a repair can change the pairs of one of them.
	for h, rs := range repairs {
		for _, r := range rs {
			h.state.Repair(r.item, r.ts, r.gone, r.come)
		}
	}
	if f.retention > 0 && f.newest-f.swept >= max(f.retention/8, 1) {
		f.drop()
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
		h.state.forget(f.forgotten())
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

// repaired appends to rs the repairs, in a state that lookup serves, of
// the events after evs[i], which has just been inserted. Each event whose
// time group starts at most PairSpan positions after i, and which is at
// most the retention after evs[i], now has evs[i] among the PairSpan events
// before its time, in place of the one before them if that one is within
// the retention.
func (f *Feed) repaired(rs []repair, evs []kept, i int, lookup func(raw string) (int32, bool)) []repair {
	start := i // where evs[q]'s time group starts, as paired finds it; i within evs[i]'s
	for q := i + 1; q < len(evs); q++ {
		if evs[q].ts != evs[q-1].ts || f.sameTime {
			start = q
		}
		if start == i {
			continue // at evs[i]'s time: its pairs are before evs[i]
		}
		if start > i+PairSpan {
			break
		}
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
		r := repair{item: item, ts: evs[q].ts}
		if j := start - PairSpan - 1; j >= 0 && evs[j].ts >= from {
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
// PairSpan events before its time, and at most the retention before it,
// that precede it in evs: the event that history.Store.Before and Events
// give for a history holding evs. It is false if lookup does not know the
// event's item.
func (f *Feed) paired(u *user, i int, lookup func(raw string) (int32, bool)) (Event, bool) {
	evs := u.evs
	item, ok := lookup(evs[i].item)
	if !ok {
		return Event{}, false
	}
	j := i
	for j > 0 && evs[j-1].ts == evs[i].ts && !f.sameTime {
		j--
	}
	first, _ := slices.BinarySearchFunc(evs, kept{ts: f.from(evs[i].ts)}, order)
	e := Event{Item: item, User: u.n, TS: evs[i].ts}
	for _, p := range evs[max(first, j-PairSpan):j] {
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
// last holder releases it.
func (f *Feed) State(key string, items int, lookup func(raw string) (int32, bool)) (*State, func()) {
	f.mu.Lock()
	defer f.mu.Unlock()
	h := f.states[key]
	if h == nil {
		newState := NewLive
		if f.scan {
			newState = New
		}
		h = &held{state: newState(items), lookup: lookup}
		h.state.retention = f.retention
		var all []Event
		for _, u := range f.users {
			for i := range u.evs {
				if e, ok := f.paired(u, i, lookup); ok {
					all = append(all, e)
				}
			}
		}
		// In time order every event goes to the end of the state's lists.
		slices.SortStableFunc(all, func(a, b Event) int { return cmp.Compare(a.TS, b.TS) })
		h.state.Add(all...)
		h.state.forget(f.forgotten()) // as the states held dropped them
		for raw, t := range f.first {
			if id, ok := lookup(raw); ok {
				h.state.first[id] = min(h.state.first[id], t)
			}
		}
		f.states[key] = h
	}
	h.refs++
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
	defer f.mu.Unlock()
	n := 0
	for _, u := range f.users {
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
