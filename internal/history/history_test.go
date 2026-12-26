package history

import (
	"context"
	"fmt"
	"math"
	"math/rand/v2"
	"slices"
	"sync"
	"testing"
	"time"

	"github.com/valkey-io/valkey-go"
)

// naiveBefore is the reference for property 1: the items of the last n distinct
// events with TS < ts (all of them if n <= 0).
func naiveBefore(events []Event, ts int64, n int) []string {
	items, _ := naiveLines(events, ts, n)
	return items
}

// naiveLines returns naiveBefore's items and the times of their events.
func naiveLines(events []Event, ts int64, n int) (items []string, times []int64) {
	var all []Event
	seen := map[uint64]bool{}
	for _, e := range events {
		if !seen[e.ID] {
			seen[e.ID] = true
			all = append(all, e)
		}
	}
	slices.SortFunc(all, order)
	for _, e := range all {
		if e.TS < ts {
			items, times = append(items, e.Item), append(times, e.TS)
		}
	}
	if n <= 0 {
		return items, times
	}
	return items[max(0, len(items)-n):], times[max(0, len(items)-n):]
}

// checkProperty1 drives a store with random events, repeated deliveries and
// queries, and returns the first disagreement with naiveBefore.
func checkProperty1(newStore func() Store, seed uint64, cases int) error {
	r := rand.New(rand.NewPCG(seed, 0))
	ctx := context.Background()
	for c := range cases {
		s := newStore()
		var sent []Event
		nEvents := r.IntN(600)
		for range nEvents {
			var e Event
			if len(sent) > 0 && r.IntN(5) == 0 {
				e = sent[r.IntN(len(sent))] // redelivery
			} else {
				ts := int64(r.IntN(50)) // few distinct times, so ties are common
				item := fmt.Sprint("i", 1+r.IntN(30))
				e = Event{ID: EventID("u", item, ts), User: "u", Item: item, TS: ts}
			}
			sent = append(sent, e)
			if err := s.Append(ctx, []Event{e}); err != nil {
				return err
			}
		}
		for range 20 {
			ts, n := int64(r.IntN(52)), r.IntN(610)-5
			got, times, err := s.Before(ctx, "u", ts, n)
			if err != nil {
				return err
			}
			if want, at := naiveLines(sent, ts, n); !slices.Equal(got, want) || !slices.Equal(times, at) {
				return fmt.Errorf("case %d: Before(ts=%d, n=%d) = %v at %v, want %v at %v", c, ts, n, got, times, want, at)
			}
		}
	}
	return nil
}

// checkProperty8 stores a random set of events once in one store and, in
// another, with repeats, shuffled and in batches of random size. It returns
// the first difference between the two at any user, time and n.
func checkProperty8(newStore func() Store, seed uint64, cases int) error {
	r := rand.New(rand.NewPCG(seed, 0))
	ctx := context.Background()
	const times = 20
	for c := range cases {
		users := 1 + r.IntN(4)
		var events []Event
		seen := map[uint64]bool{}
		for range r.IntN(200) {
			user, item, ts := fmt.Sprint("u", r.IntN(users)), fmt.Sprint("i", 1+r.IntN(30)), int64(r.IntN(times))
			if e := (Event{ID: EventID(user, item, ts), User: user, Item: item, TS: ts}); !seen[e.ID] {
				seen[e.ID] = true
				events = append(events, e)
			}
		}
		once, many := newStore(), newStore()
		if err := once.Append(ctx, events); err != nil {
			return err
		}
		deliveries := slices.Clone(events)
		for _, e := range events {
			for range r.IntN(3) {
				deliveries = append(deliveries, e)
			}
		}
		r.Shuffle(len(deliveries), func(i, j int) { deliveries[i], deliveries[j] = deliveries[j], deliveries[i] })
		for len(deliveries) > 0 {
			k := 1 + r.IntN(min(len(deliveries), 20))
			if err := many.Append(ctx, deliveries[:k]); err != nil {
				return err
			}
			deliveries = deliveries[k:]
		}
		for u := range users {
			user := fmt.Sprint("u", u)
			for ts := range int64(times + 2) {
				for _, n := range []int{0, 1, 7} {
					want, _, err := once.Before(ctx, user, ts, n)
					if err != nil {
						return err
					}
					got, _, err := many.Before(ctx, user, ts, n)
					if err != nil {
						return err
					}
					if !slices.Equal(got, want) {
						return fmt.Errorf("case %d: Before(%s, ts=%d, n=%d) = %v after repeated, shuffled delivery, %v after one", c, user, ts, n, got, want)
					}
				}
			}
		}
	}
	return nil
}

// inclusive is the broken variant of property 1: its upper bound is closed,
// so it also returns the events at the request time.
type inclusive struct{ Store }

func (s inclusive) Before(ctx context.Context, user string, ts int64, n int) ([]string, []int64, error) {
	return s.Store.Before(ctx, user, ts+1, n)
}

// bySequence is the broken variant of property 8: it stores each event
// under its delivery number in place of its ID, so a repeated delivery is
// stored again.
type bySequence struct {
	Store
	n *uint64
}

func (s bySequence) Append(ctx context.Context, events []Event) error {
	events = slices.Clone(events)
	for i := range events {
		*s.n++
		events[i].ID = *s.n
	}
	return s.Store.Append(ctx, events)
}

// byArrival is a second broken variant of property 8: it stores each event
// once, but under the number of its first delivery, so events at one time
// are ordered by arrival.
type byArrival struct {
	Store
	first map[uint64]uint64
}

func (s byArrival) Append(ctx context.Context, events []Event) error {
	events = slices.Clone(events)
	for i, e := range events {
		if _, ok := s.first[e.ID]; !ok {
			s.first[e.ID] = uint64(len(s.first))
		}
		events[i].ID = s.first[e.ID]
	}
	return s.Store.Append(ctx, events)
}

// forEachStore runs a contract test against every Store implementation.
// newStore returns an empty store on each call; cases is the number of
// random cases a property check should run, fewer where an operation is a
// network round trip.
func forEachStore(t *testing.T, f func(t *testing.T, newStore func() Store, cases int)) {
	t.Run("memory", func(t *testing.T) { f(t, func() Store { return NewMemory(0) }, 300) })
	t.Run("valkey", func(t *testing.T) { f(t, valkeyStores(t), 40) })
}

func TestProperty1PointInTime(t *testing.T) {
	forEachStore(t, func(t *testing.T, newStore func() Store, cases int) {
		if err := checkProperty1(newStore, 1, cases); err != nil {
			t.Fatal(err)
		}
	})
}

func TestProperty1CatchesBrokenVariant(t *testing.T) {
	forEachStore(t, func(t *testing.T, newStore func() Store, cases int) {
		if err := checkProperty1(func() Store { return inclusive{newStore()} }, 1, cases); err == nil {
			t.Fatal("the check passed a store that returns events at the request time")
		}
	})
}

func TestProperty8RedeliveryAndOrder(t *testing.T) {
	forEachStore(t, func(t *testing.T, newStore func() Store, cases int) {
		if err := checkProperty8(newStore, 1, cases); err != nil {
			t.Fatal(err)
		}
	})
}

func TestProperty8CatchesBrokenVariant(t *testing.T) {
	forEachStore(t, func(t *testing.T, newStore func() Store, cases int) {
		if err := checkProperty8(func() Store { return bySequence{newStore(), new(uint64)} }, 1, cases); err == nil {
			t.Fatal("the check passed a store that stores a repeated delivery again")
		}
		if err := checkProperty8(func() Store { return byArrival{newStore(), map[uint64]uint64{}} }, 1, cases); err == nil {
			t.Fatal("the check passed a store that orders events at one time by arrival")
		}
	})
}

// Events at the same time are ordered by ID as a number, in every store:
// IDs whose decimal or unpadded form sorts otherwise as text.
func TestSameTimeOrderIsByEventID(t *testing.T) {
	ids := []uint64{2, 10, 0x100, 0x0a00000000000000, 1 << 63, math.MaxUint64}
	forEachStore(t, func(t *testing.T, newStore func() Store, _ int) {
		s, ctx := newStore(), context.Background()
		var want []string
		for i, id := range ids {
			want = append(want, fmt.Sprint("i", i))
			if i > 0 && ids[i-1] >= id {
				t.Fatal("ids must ascend")
			}
		}
		for _, i := range rand.Perm(len(ids)) {
			if err := s.Append(ctx, []Event{{ID: ids[i], User: "u", Item: want[i], TS: 5}}); err != nil {
				t.Fatal(err)
			}
		}
		for n, want := range map[int][]string{0: want, 2: want[len(want)-2:]} {
			if got, _, err := s.Before(ctx, "u", 6, n); err != nil || !slices.Equal(got, want) {
				t.Fatalf("Before(n=%d) = %v, %v, want %v", n, got, err, want)
			}
		}
	})
}

// The largest event time is stored exactly, and a request time beyond it
// sees every event.
func TestMaxTS(t *testing.T) {
	forEachStore(t, func(t *testing.T, newStore func() Store, _ int) {
		s, ctx := newStore(), context.Background()
		if err := s.Append(ctx, []Event{{ID: 1, User: "u", Item: "a", TS: MaxTS - 1}, {ID: 2, User: "u", Item: "b", TS: MaxTS}}); err != nil {
			t.Fatal(err)
		}
		for ts, want := range map[int64][]string{MaxTS - 1: nil, MaxTS: {"a"}, MaxTS + 1: {"a", "b"}, math.MaxInt64: {"a", "b"}} {
			if got, _, err := s.Before(ctx, "u", ts, 0); err != nil || !slices.Equal(got, want) {
				t.Fatalf("Before(ts=%d) = %v, %v, want %v", ts, got, err, want)
			}
		}
	})
}

// One Append of many users and of one long history, as a preload sends it,
// stores every event.
func TestLargeBatch(t *testing.T) {
	forEachStore(t, func(t *testing.T, newStore func() Store, _ int) {
		s, ctx := newStore(), context.Background()
		var events []Event
		for i := range 2500 {
			ts := int64(1 + i%700)
			events = append(events, Event{ID: EventID("long", fmt.Sprint(i), ts), User: "long", Item: fmt.Sprint(i), TS: ts})
		}
		for u := range 350 {
			user := fmt.Sprint("u", u)
			events = append(events, Event{ID: EventID(user, "a", 3), User: user, Item: "a", TS: 3})
		}
		if err := s.Append(ctx, events); err != nil {
			t.Fatal(err)
		}
		if got, _, err := s.Before(ctx, "long", 701, 0); err != nil || !slices.Equal(got, naiveBefore(events[:2500], 701, 0)) {
			t.Fatalf("the long history has %d events, %v", len(got), err)
		}
		for u := range 350 {
			if got, _, err := s.Before(ctx, fmt.Sprint("u", u), 4, 0); err != nil || !slices.Equal(got, []string{"a"}) {
				t.Fatalf("user %d: %v, %v", u, got, err)
			}
		}
	})
}

// An event keeps its first time: storing its ID again with another time
// changes nothing, in every store.
func TestStoredEventIsNotChanged(t *testing.T) {
	forEachStore(t, func(t *testing.T, newStore func() Store, _ int) {
		s, ctx := newStore(), context.Background()
		for _, ts := range []int64{5, 1, 9} {
			if err := s.Append(ctx, []Event{{ID: 7, User: "u", Item: "a", TS: ts}}); err != nil {
				t.Fatal(err)
			}
		}
		for ts, want := range map[int64][]string{5: nil, 6: {"a"}, 10: {"a"}} {
			if got, _, err := s.Before(ctx, "u", ts, 0); err != nil || !slices.Equal(got, want) {
				t.Fatalf("Before(ts=%d) = %v, %v, want %v", ts, got, err, want)
			}
		}
	})
}

func TestUsersAreSeparate(t *testing.T) {
	forEachStore(t, func(t *testing.T, newStore func() Store, _ int) {
		s, ctx := newStore(), context.Background()
		if err := s.Append(ctx, []Event{{ID: 1, User: "a", Item: "x", TS: 1}, {ID: 2, User: "b", Item: "y", TS: 1}}); err != nil {
			t.Fatal(err)
		}
		for user, want := range map[string][]string{"a": {"x"}, "c": nil} {
			got, _, err := s.Before(ctx, user, 2, 10)
			if err != nil || !slices.Equal(got, want) {
				t.Fatalf("%s: %v, %v", user, got, err)
			}
		}
	})
}

func TestConcurrentAppendAndRead(t *testing.T) {
	forEachStore(t, func(t *testing.T, newStore func() Store, _ int) {
		s, ctx := newStore(), context.Background()
		var wg sync.WaitGroup
		for w := range 8 {
			wg.Go(func() {
				for i := range 500 {
					u := fmt.Sprint("u", i%10)
					if err := s.Append(ctx, []Event{{ID: uint64(w*1000 + i), User: u, Item: fmt.Sprint(i), TS: int64(i)}}); err != nil {
						t.Error(err)
						return
					}
					if _, _, err := s.Before(ctx, u, int64(i), 50); err != nil {
						t.Error(err)
						return
					}
				}
			})
		}
		wg.Wait()
		for i := range 10 {
			got, _, err := s.Before(ctx, fmt.Sprint("u", i), 1<<40, 0)
			if err != nil {
				t.Fatal(err)
			}
			if len(got) != 8*50 {
				t.Fatalf("user %d has %d events, want %d", i, len(got), 8*50)
			}
		}
	})
}

func TestEventID(t *testing.T) {
	// The ID must not change across processes and releases: stored histories depend on it.
	// Computed with tools/bundle/fresh.py's event_id.
	if got := EventID("u", "i", 1); got != 0x34d8a4c785e89872 {
		t.Fatalf("EventID changed: %#x", got)
	}
	if EventID("ab", "c", 1) == EventID("a", "bc", 1) {
		t.Fatal("field boundaries collide")
	}
}

// retained sets the retention of a store made by NewMemory or NewValkey.
func retained(s Store, r time.Duration) Store {
	switch s := s.(type) {
	case *Memory:
		s.retention = r.Milliseconds()
	case *Valkey:
		s.retention = r.Milliseconds()
	}
	return s
}

// stored returns the number of the user's events a store holds.
func stored(t *testing.T, s Store, user string) int {
	t.Helper()
	switch s := s.(type) {
	case *Memory:
		sh := &s.shards[s.shard(user)]
		sh.RLock()
		defer sh.RUnlock()
		return len(sh.users[user])
	case *Valkey:
		var n int64
		err := s.c.Do(context.Background(), func(c valkey.Client) (err error) {
			n, err = c.Do(context.Background(), c.B().Zcard().Key(s.prefix+user).Build()).AsInt64()
			return err
		})
		if err != nil {
			t.Fatal(err)
		}
		return int(n)
	}
	t.Fatalf("no count for %T", s)
	return 0
}

// With a retention R, a read at ts sees the latest stored events in
// [ts - R, ts) and none before; once a user's newest event is more than R
// after the others, the store holds those no longer, and a user whose
// events are all older than R is dropped (in Valkey, the key expires
// within R).
func TestRetention(t *testing.T) {
	const second = 1000 // ms; Valkey expires the keys R after their last write
	r := 10 * time.Second
	forEachStore(t, func(t *testing.T, newStore func() Store, _ int) {
		ctx := context.Background()
		// Random order and batches: the reads at and after the newest event.
		s := retained(newStore(), r)
		var events []Event
		at := map[string]int64{}
		for k := range 40 {
			ts := int64(1+k/2) * second // two events a second
			item := fmt.Sprint("e", k)
			events = append(events, Event{ID: EventID("u", item, ts), User: "u", Item: item, TS: ts})
			at[item] = ts
		}
		rand.New(rand.NewPCG(1, 0)).Shuffle(len(events), func(i, j int) { events[i], events[j] = events[j], events[i] })
		for batch := range slices.Chunk(events, 7) {
			if err := s.Append(ctx, batch); err != nil {
				t.Fatal(err)
			}
		}
		for ts := int64(0); ts <= 32*second; ts += second / 2 {
			for _, n := range []int{0, 3, 500} {
				got, _, err := s.Before(ctx, "u", ts, n)
				if err != nil {
					t.Fatal(err)
				}
				for _, item := range got {
					if at[item] < ts-r.Milliseconds() || at[item] >= ts {
						t.Fatalf("Before(ts=%d, n=%d) returned the event at %d, outside [ts - %d, ts)", ts, n, at[item], r.Milliseconds())
					}
				}
				var window []Event
				for _, e := range events {
					if e.TS >= ts-r.Milliseconds() {
						window = append(window, e)
					}
				}
				if want := naiveBefore(window, ts, n); ts >= 20*second && !slices.Equal(got, want) {
					t.Fatalf("Before(ts=%d, n=%d) = %v, want %v", ts, n, got, want)
				}
			}
		}
		// Open: the events at and after ts too, and none before ts - R.
		for ts := 20 * int64(second); ts <= 32*second; ts += second / 2 {
			var window []Event
			for _, e := range events {
				if e.TS >= ts-r.Milliseconds() {
					window = append(window, e)
				}
			}
			for _, n := range []int{0, 3} {
				if got, _, err := s.Before(ctx, "u", Open(ts), n); err != nil || !slices.Equal(got, naiveBefore(window, MaxTS, n)) {
					t.Fatalf("Before(Open(%d), n=%d) = %v, %v, want %v", ts, n, got, err, naiveBefore(window, MaxTS, n))
				}
			}
		}
		// In time order: older events go as newer ones arrive.
		s = retained(newStore(), r)
		if err := s.Append(ctx, []Event{{ID: 1, User: "idle", Item: "a", TS: second}}); err != nil {
			t.Fatal(err)
		}
		for k := range 40 {
			ts := int64(1+k) * second
			if err := s.Append(ctx, []Event{{ID: uint64(10 + k), User: "u", Item: fmt.Sprint(k), TS: ts}}); err != nil {
				t.Fatal(err)
			}
		}
		if got := stored(t, s, "u"); got != 11 {
			t.Errorf("the store holds %d of u's events, want 11: those at 30 s to 40 s", got)
		}
		if v, ok := s.(*Valkey); ok {
			for _, user := range []string{"u", "idle"} {
				var ttl int64
				err := v.c.Do(ctx, func(c valkey.Client) (err error) {
					ttl, err = c.Do(ctx, c.B().Pttl().Key(v.prefix+user).Build()).AsInt64()
					return err
				})
				if err != nil || ttl <= 0 || ttl > r.Milliseconds() {
					t.Errorf("%s's history expires in %d ms, %v; want within %d ms", user, ttl, err, r.Milliseconds())
				}
			}
		} else if got := stored(t, s, "idle"); got != 0 {
			t.Errorf("the store holds %d events of a user whose last event is 39 s before the newest", got)
		}
	})
}
