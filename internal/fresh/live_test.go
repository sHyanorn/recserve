package fresh

import (
	"cmp"
	"context"
	"fmt"
	"math"
	"math/rand/v2"
	"runtime"
	"slices"
	"strconv"
	"sync"
	"testing"

	"github.com/sHyanorn/recserve/internal/dataset"
	"github.com/sHyanorn/recserve/internal/history"
)

// same reports whether two lists hold the same entries in the same order and
// are both nil or both not.
func same[T comparable](a, b []T) bool { return slices.Equal(a, b) && (a == nil) == (b == nil) }

// compareAll is compare with every list length from 0 to past the number
// of items, and nil and empty lists told apart.
func compareAll(got, want reader, ts, w int64) error {
	for n := range testItems + 2 {
		if g, x := got.Popular(ts, w, n), want.Popular(ts, w, n); !same(g, x) {
			return fmt.Errorf("Popular(ts=%d, w=%d, n=%d) = %v, want %v", ts, w, n, g, x)
		}
		if g, x := got.BestSellers(ts, w, n), want.BestSellers(ts, w, n); !same(g, x) {
			return fmt.Errorf("BestSellers(ts=%d, w=%d, n=%d) = %v, want %v", ts, w, n, g, x)
		}
	}
	for item := int32(1); item <= testItems; item++ {
		for n := range testItems + 2 {
			if g, x := got.Row(item, ts, n), want.Row(item, ts, n); !same(g, x) {
				return fmt.Errorf("Row(%d, ts=%d, n=%d) = %v, want %v", item, ts, n, g, x)
			}
		}
	}
	return compare(got, want, ts, w)
}

// checkLive gives a state made by NewLive, changed by broken, and one made
// by New, both with a retention of 0, 3, 7 or 15, the same random events,
// many at one time, mostly in time order with some late, a few at a time,
// and after some of those the same repair of an event given, one of its
// pairs taken away and one added, and with a retention the same drop of
// the events and pairs before a time near the latest event less the
// retention. Between them it reads both at times near the latest event
// added, at times far from it and at event times, which must be equal. It
// returns the paths the reads took, summed.
func checkLive(seed uint64, cases int, broken func(*State)) ([4]uint64, error) {
	var paths [4]uint64
	r := rand.New(rand.NewPCG(seed, 0))
	ctx := context.Background()
	for c := range cases {
		users := 1 + r.IntN(4)
		var rows []dataset.Row
		var stored []history.Event
		ids := map[uint64]bool{}
		for range r.IntN(150) {
			row := dataset.Row{User: fmt.Sprint("u", r.IntN(users)), Item: strconv.Itoa(1 + r.IntN(testItems+1)), TS: int64(r.IntN(30))}
			e := history.Event{ID: history.EventID(row.User, row.Item, row.TS), User: row.User, Item: row.Item, TS: row.TS}
			if !ids[e.ID] {
				ids[e.ID] = true
				rows, stored = append(rows, row), append(stored, e)
			}
		}
		h := history.NewMemory(0)
		if err := h.Append(ctx, stored); err != nil {
			return paths, err
		}
		events, err := Events(ctx, h, lookup, rows)
		if err != nil {
			return paths, err
		}
		slices.SortStableFunc(events, func(a, b Event) int { return cmp.Compare(a.TS, b.TS) })
		for i := range events {
			if r.IntN(5) == 0 { // late: taken after later events
				j := i + r.IntN(len(events)-i)
				events[i], events[j] = events[j], events[i]
			}
		}
		got, want := NewLive(testItems), New(testItems)
		retention := []int64{0, 3, 7, 15}[r.IntN(4)]
		got.retention, want.retention = retention, retention
		broken(got)
		var latest int64
		forgotten := int64(math.MinInt64)
		var given []Event
		for len(events) > 0 {
			k := min(len(events), 1+r.IntN(4))
			got.Add(events[:k]...)
			want.Add(events[:k]...)
			for _, e := range events[:k] {
				latest = max(latest, e.TS)
			}
			given = append(given, events[:k]...)
			events = events[k:]
			if retention > 0 && r.IntN(3) == 0 {
				forgotten = max(forgotten, latest-retention-int64(r.IntN(3)))
				got.forget(forgotten)
				want.forget(forgotten)
				given = slices.DeleteFunc(given, func(e Event) bool { return e.TS < forgotten })
			}
			if r.IntN(3) == 0 && len(given) > 0 {
				e := &given[r.IntN(len(given))]
				var gone []int32
				if len(e.Prev) > 0 {
					j := r.IntN(len(e.Prev))
					gone = []int32{e.Prev[j]}
					e.Prev = slices.Delete(e.Prev, j, j+1)
				}
				come := []int32{int32(1 + r.IntN(testItems))}
				e.Prev = append(e.Prev, come...)
				got.Repair(e.Item, e.TS, gone, come)
				want.Repair(e.Item, e.TS, gone, come)
			}
			for range 1 + r.IntN(3) {
				ts := latest + int64(r.IntN(5)) - 1
				switch r.IntN(6) {
				case 0:
					ts = int64(r.IntN(33)) - 1
				case 1:
					ts = rows[r.IntN(len(rows))].TS
				}
				w := []int64{1, 3, 7, 40}[r.IntN(4)]
				if err := compareAll(got, want, ts, w); err != nil {
					return paths, fmt.Errorf("case %d: %w", c, err)
				}
				if g, x := got.NewCustomerSellers(ts, w/2+1, 3), want.BestSellers(ts, w/2+1, 3); !same(g, x) {
					return paths, fmt.Errorf("case %d: NewCustomerSellers(ts=%d, w=%d) = %v, want %v", c, ts, w/2+1, g, x)
				}
			}
		}
		a, b, m, rb := got.Paths()
		paths[0], paths[1], paths[2], paths[3] = paths[0]+a, paths[1]+b, paths[2]+m, paths[3]+rb
	}
	return paths, nil
}

func TestLiveEqualsNew(t *testing.T) {
	paths, err := checkLive(1, 300, func(*State) {})
	if err != nil {
		t.Fatal(err)
	}
	for i, name := range []string{"rows ranked", "rows counted", "windows moved", "windows rebuilt"} {
		if paths[i] == 0 {
			t.Errorf("no read took the path %s", name)
		}
	}
}

func TestLiveCatchesBrokenVariants(t *testing.T) {
	for _, v := range []struct {
		name  string
		apply func(*State)
	}{
		{"keeps the pairs at ts or later in a row", func(s *State) { s.live.noTail = true }},
		{"keeps a block's IDs in arrival order", func(s *State) {
			for i := range s.live.rows {
				s.live.rows[i].appendTies = true
			}
			s.live.windows[0].events.appendTies = true
		}},
		{"counts each event of a user as a user", func(s *State) { s.live.windows[0].everyEvent = true }},
		{"counts each event of a user as a user of a new customer's list", func(s *State) { s.live.windows[1].everyEvent = true }},
		{"leaves an event added inside the window out of it", func(s *State) { s.live.skipLate = true }},
		{"walks only a row's first n IDs before leaving out later pairs", func(s *State) { s.live.shortWalk = true }},
		{"keeps the pairs before ts less the retention in a row", func(s *State) { s.live.noHead = true }},
		{"leaves the events it drops in the window", func(s *State) { s.live.keepGone = true }},
	} {
		if _, err := checkLive(1, 300, v.apply); err == nil {
			t.Errorf("the check passed a state that %s", v.name)
		}
	}
}

// pairs returns events that pair item 1 with partner at each time.
func pairs(partner int32, times ...int64) []Event {
	var out []Event
	for _, ts := range times {
		out = append(out, Event{Item: 1, TS: ts, Prev: []int32{partner}})
	}
	return out
}

// A row less its pairs at ts or later: the partner first over all pairs
// falls behind, and one whose pairs are all later leaves the row.
func TestLiveRowLessLaterPairs(t *testing.T) {
	s := NewLive(4)
	s.Add(pairs(2, 5, 6, 7)...)
	s.Add(pairs(3, 1, 2)...)
	s.Add(pairs(4, 0, 0)...)
	if got := s.Row(1, 6, 1); !slices.Equal(got, row(3, 2)) {
		t.Errorf("Row(1, 6, 1) = %v, want 3 twice: before 6 item 2 has one pair", got)
	}
	if got := s.Row(1, 5, 5); !slices.Equal(got, row(3, 2, 4, 2)) {
		t.Errorf("Row(1, 5, 5) = %v, want 3 and 4, twice each: item 2's pairs are all at 5 or later", got)
	}
	if got := s.Row(1, 8, 5); !slices.Equal(got, row(2, 3, 3, 2, 4, 2)) {
		t.Errorf("Row(1, 8, 5) = %v, want 2 three times, 3 and 4 twice", got)
	}
	if ranked, counted, _, _ := s.Paths(); ranked != 3 || counted != 0 {
		t.Errorf("paths %d ranked and %d counted, want 3 and 0", ranked, counted)
	}
}

// An event added late inside the window last read counts in the next
// read; the window moves back and forth and is rebuilt far away.
func TestLiveWindow(t *testing.T) {
	s, want := NewLive(testItems), New(testItems)
	add := func(evs ...Event) { s.Add(evs...); want.Add(evs...) }
	read := func(ts, w int64) {
		t.Helper()
		if err := compareAll(s, want, ts, w); err != nil {
			t.Error(err)
		}
	}
	for ts := range int64(5) {
		add(Event{Item: 1, TS: ts})
	}
	if got := s.Popular(10, 10, 3); !slices.Equal(got, []int32{1}) {
		t.Errorf("Popular(10, 10) = %v, want [1]", got)
	}
	add(Event{Item: 2, TS: 3}, Event{Item: 2, TS: 4}, Event{Item: 3, TS: 12})
	if got := s.Popular(10, 10, 3); !slices.Equal(got, []int32{1, 2}) {
		t.Errorf("Popular(10, 10) after two late events = %v, want [1 2]", got)
	}
	read(4, 3)
	read(13, 10)
	read(100, 10)
	read(13, 10)
	if _, _, moved, rebuilt := s.Paths(); moved == 0 || rebuilt == 0 {
		t.Errorf("windows moved %d and rebuilt %d, want both above 0", moved, rebuilt)
	}
}

// A read that comes while many events are added waits for one of them and not
// for all, and Recent reads every item at one moment (D179).
func TestReadWhileManyAreAdded(t *testing.T) {
	var evs []Event
	for i := range 5000 { // item 2, item 1 and so on: item 1 is never ahead, and at most one behind
		evs = append(evs, Event{Item: int32(2 - i%2), TS: int64(i)})
	}
	items := append(append([]int32{1}, slices.Repeat([]int32{3}, 50)...), 2)
	s := NewLive(testItems)
	s.mu.RLock()
	var wg sync.WaitGroup
	wg.Go(func() { s.Add(evs...) })
	for s.mu.TryRLock() { // until Add waits for the lock
		s.mu.RUnlock()
		runtime.Gosched()
	}
	s.mu.RUnlock()
	got := s.Recent(items, [2]int64{0, 0}, math.MaxInt64)
	wg.Wait()
	one, two := got[1].Counts[0], got[2].Counts[0]
	if n := one + two; n == 0 || n == len(evs) {
		t.Errorf("the read saw %d of %d events, want some", n, len(evs))
	}
	if two-one != 0 && two-one != 1 {
		t.Errorf("the read saw %d events of item 1 and %d of item 2, which no moment had", one, two)
	}
}

// Reads from several goroutines while events are added leave a live
// state whose reads equal New's; under -race this also checks the locks.
func TestLiveConcurrentReads(t *testing.T) {
	s, want := NewLive(testItems), New(testItems)
	r := rand.New(rand.NewPCG(2, 0))
	var evs []Event
	for i := range 400 {
		e := Event{Item: int32(1 + r.IntN(testItems)), TS: int64(r.IntN(100))}
		if i%3 == 0 {
			e.Prev = []int32{int32(1 + r.IntN(testItems))}
		}
		evs = append(evs, e)
	}
	want.Add(evs...)
	var wg sync.WaitGroup
	for g := range 4 {
		wg.Go(func() {
			for i := range 200 {
				ts := int64((i*7 + g*13) % 110)
				s.Popular(ts, 10, 5)
				s.Row(int32(1+i%testItems), ts, 5)
			}
		})
	}
	for i := 0; i < len(evs); i += 20 {
		s.Add(evs[i : i+20]...)
	}
	wg.Wait()
	for ts := int64(0); ts <= 110; ts += 5 {
		if err := compareAll(s, want, ts, 10); err != nil {
			t.Fatal(err)
		}
	}
}
