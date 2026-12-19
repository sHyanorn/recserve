package fresh

import (
	"cmp"
	"context"
	"fmt"
	"math/rand/v2"
	"os"
	"path/filepath"
	"runtime"
	"slices"
	"strconv"
	"testing"
	"time"

	"golang.org/x/sys/unix"

	"github.com/sHyanorn/recserve/internal/dataset"
	"github.com/sHyanorn/recserve/internal/history"
)

func event(user, item string, ts int64) history.Event {
	return history.Event{ID: history.EventID(user, item, ts, dataset.Kind), User: user, Item: item, TS: ts}
}

// checkFeed sends a feed with a retention of 0, 3, 7 or 15 random events,
// many at one time: each user's in time order but for one in five moved
// after later events of the user, those at one time in any order, the
// users' interleaved at random, and one in ten sent again later. A state
// held from the start, and one built from the events kept at the end, must
// read as a state given the events by Events through a history that holds
// them; with a retention, as a naive count with it, at the latest event's
// time and up to the retention after it, with windows within it. broken
// sets a feed's broken variant.
func checkFeed(seed uint64, cases int, broken func(*Feed)) error {
	r := rand.New(rand.NewPCG(seed, 0))
	ctx := context.Background()
	for c := range cases {
		byUser := make([][]history.Event, 1+r.IntN(4))
		var rows []dataset.Row
		var stored []history.Event
		ids := map[uint64]bool{}
		for range r.IntN(120) {
			u := r.IntN(len(byUser))
			row := dataset.Row{User: fmt.Sprint("u", u), Item: strconv.Itoa(1 + r.IntN(testItems+1)), TS: int64(r.IntN(30))}
			e := event(row.User, row.Item, row.TS)
			if !ids[e.ID] {
				ids[e.ID] = true
				rows, stored = append(rows, row), append(stored, e)
				byUser[u] = append(byUser[u], e)
			}
		}
		for _, evs := range byUser {
			r.Shuffle(len(evs), func(i, j int) { evs[i], evs[j] = evs[j], evs[i] })
			slices.SortStableFunc(evs, func(a, b history.Event) int { return cmp.Compare(a.TS, b.TS) })
			for i := len(evs) - 1; i >= 0; i-- {
				if r.IntN(5) == 0 { // late: moved after later events of its user
					j := i + r.IntN(len(evs)-i)
					e := evs[i]
					copy(evs[i:j], evs[i+1:j+1])
					evs[j] = e
				}
			}
		}
		var sent []history.Event
		for left := len(stored); left > 0; left-- {
			u := r.IntN(len(byUser))
			for len(byUser[u]) == 0 {
				u = (u + 1) % len(byUser)
			}
			sent = append(sent, byUser[u][0])
			byUser[u] = byUser[u][1:]
		}
		for i := range sent {
			if r.IntN(10) == 0 {
				sent = slices.Insert(sent, i+1+r.IntN(len(sent)-i), sent[i])
			}
		}

		retention := []int64{0, 3, 7, 15}[r.IntN(4)]
		f := NewFeed(time.Duration(retention) * time.Millisecond)
		broken(f)
		held, release := f.State("held", testItems, lookup)
		for len(sent) > 0 {
			n := min(len(sent), 1+r.IntN(5))
			f.Add(sent[:n]...)
			sent = sent[n:]
		}
		built, _ := f.State("built", testItems, lookup)
		release()

		h := history.NewMemory(0)
		if err := h.Append(ctx, stored); err != nil {
			return err
		}
		events, err := Events(ctx, h, lookup, rows)
		if err != nil {
			return err
		}
		var want reader
		times := []int64{-1, 31, int64(r.IntN(32))}
		for _, row := range rows {
			times = append(times, row.TS)
		}
		windows := []int64{1, 3, 7, 40}
		if retention == 0 {
			s := New(testItems)
			s.Add(events...)
			want = s
		} else {
			slices.SortFunc(stored, func(a, b history.Event) int { return cmp.Or(cmp.Compare(a.TS, b.TS), cmp.Compare(a.ID, b.ID)) })
			want = naive{events: stored, retention: retention}
			var latest int64
			for _, e := range stored {
				latest = max(latest, e.TS)
			}
			times = []int64{latest, latest + 1 + r.Int64N(retention)}
			windows = []int64{1, retention}
		}
		for _, ts := range times {
			w := windows[r.IntN(len(windows))]
			if err := compare(held, want, ts, w); err != nil {
				return fmt.Errorf("case %d, the state held while the events arrived: %w", c, err)
			}
			if err := compare(built, want, ts, w); err != nil {
				return fmt.Errorf("case %d, the state built from the events kept: %w", c, err)
			}
		}
	}
	return nil
}

func TestFeedPairsAsEvents(t *testing.T) {
	if err := checkFeed(1, 300, func(*Feed) {}); err != nil {
		t.Fatal(err)
	}
}

// The states of a feed made by NewScanFeed, made by New, pass the same check.
func TestScanFeedPairsAsEvents(t *testing.T) {
	if err := checkFeed(1, 300, func(f *Feed) { f.scan = true }); err != nil {
		t.Fatal(err)
	}
}

func TestFeedCatchesBrokenVariants(t *testing.T) {
	if err := checkFeed(1, 300, func(f *Feed) { f.repeat = true }); err == nil {
		t.Error("the check passed a feed that keeps an event taken twice")
	}
	if err := checkFeed(1, 300, func(f *Feed) { f.sameTime = true }); err == nil {
		t.Error("the check passed a feed that pairs events at one time")
	}
	if err := checkFeed(1, 300, func(f *Feed) { f.noRepair = true }); err == nil {
		t.Error("the check passed a feed that leaves the pairs of the events after a late one")
	}
	if err := checkFeed(1, 300, func(f *Feed) { f.allAges = true }); err == nil {
		t.Error("the check passed a feed that pairs an event with those more than the retention before it")
	}
}

// An event taken after later events of its user pairs with them in the
// states held, as in a state built afterwards from the events kept: in
// the same call to Add, and in a later call that pushes an earlier event
// out of the five latest before one of them.
func TestFeedLateEvent(t *testing.T) {
	f := NewFeed(0)
	held, _ := f.State("held", testItems, lookup)
	if added, skipped := f.Add(event("u", "1", 10), event("u", "2", 5), event("u", "2", 5)); added != 2 || skipped != 1 {
		t.Fatalf("Add = %d added, %d skipped; want 2 and 1", added, skipped)
	}
	if got := held.Row(1, 11, 5); !slices.Equal(got, []int32{2}) {
		t.Errorf("held Row(1, 11) = %v, want [2]: the event at 5 is before the one at 10", got)
	}
	f.Add(event("u", "3", 1), event("u", "4", 2), event("u", "5", 3), event("u", "6", 4))
	f.Add(event("u", "7", 6))
	built, _ := f.State("built", testItems, lookup)
	for _, s := range []struct {
		name  string
		state *State
	}{{"held", held}, {"built", built}} {
		if got := s.state.Row(1, 11, 6); !slices.Equal(got, []int32{2, 4, 5, 6, 7}) {
			t.Errorf("%s Row(1, 11) = %v, want [2 4 5 6 7]: the item at 1 is not among the five latest before 10", s.name, got)
		}
		if got := s.state.Row(3, 11, 6); !slices.Equal(got, []int32{2, 4, 5, 6, 7}) {
			t.Errorf("%s Row(3, 11) = %v, want [2 4 5 6 7]", s.name, got)
		}
	}
	if got := built.Count(2, 0, 11); got != 1 {
		t.Errorf("built Count(2) = %d, want 1: the event sent twice is kept once", got)
	}
}

// Holders of one key share a state; an event reaches every state held; a
// state is dropped when its last holder releases it, and built anew from
// every event kept when asked for again.
func TestFeedStates(t *testing.T) {
	shifted := func(raw string) (int32, bool) { // other internal IDs
		id, ok := lookup(raw)
		return testItems + 1 - id, ok
	}
	f := NewFeed(0)
	f.Add(event("u", "1", 1), event("u", "2", 2))
	a, releaseA := f.State("a", testItems, lookup)
	a2, releaseA2 := f.State("a", testItems, lookup)
	b, releaseB := f.State("b", testItems, shifted)
	if a != a2 || a == b {
		t.Fatal("holders of one key do not share a state, or two keys share one")
	}
	releaseA()
	releaseA() // a second call releases nothing
	f.Add(event("u", "3", 3))
	if a.Count(3, 0, 4) != 1 || b.Count(testItems-2, 0, 4) != 1 {
		t.Fatal("an event did not reach every state held")
	}
	if got := b.Row(testItems+1-3, 4, 5); !slices.Equal(got, []int32{testItems + 1 - 2, testItems + 1 - 1}) {
		t.Errorf("b Row(3) = %v, want items 2 and 1 in b's IDs", got)
	}
	releaseA2()
	releaseB()
	f.Add(event("u", "4", 4))
	if a.Count(4, 0, 5) != 0 {
		t.Error("an event reached a state no longer held")
	}
	again, _ := f.State("a", testItems, lookup)
	if again == a || again.Count(4, 0, 5) != 1 || again.Count(1, 0, 5) != 1 {
		t.Error("a state asked for again is not built anew from every event kept")
	}
	if f.Len() != 4 {
		t.Errorf("Len = %d, want 4", f.Len())
	}
}

// BenchmarkFeedLateEvent takes events into a feed that holds the train
// split of RECSERVE_DATA's category, RECSERVE_CATEGORY or Video_Games,
// with a state made by NewLive over the items of the train and valid
// splits. Op j takes a burst of n events of the user of the valid split's
// event j, on the items of that split's events j to j + n - 1, at times
// after every event held, one at a time: in time order when j is even,
// and late when j is odd, the earliest taken last, so that it enters the
// pairs of the n - 1 others. It reports the mean CPU time of each kind of
// burst, which on a shared machine leaves out the waits for a core; their
// difference is the cost of an event taken after n - 1 later events of
// its user, less that of one in time order. Its -benchtime must not
// exceed the valid split's events less 5.
func BenchmarkFeedLateEvent(b *testing.B) {
	data := os.Getenv("RECSERVE_DATA")
	if data == "" {
		b.Skip("RECSERVE_DATA not set")
	}
	category := cmp.Or(os.Getenv("RECSERVE_CATEGORY"), "Video_Games")
	var split [2][]dataset.Row
	ids := map[string]int32{}
	for k, name := range []string{"train", "valid"} {
		rows, err := dataset.Read(filepath.Join(data, category+"."+name+".csv.gz"))
		if err != nil {
			b.Fatal(err)
		}
		split[k] = rows
		for _, r := range rows {
			if ids[r.Item] == 0 {
				ids[r.Item] = int32(len(ids) + 1)
			}
		}
	}
	train, valid := split[0], split[1]
	held := make([]history.Event, len(train))
	var last int64
	for i, r := range train {
		held[i] = event(r.User, r.Item, r.TS)
		last = max(last, r.TS)
	}
	for _, n := range []int{2, 6} {
		b.Run(fmt.Sprint(n), func(b *testing.B) {
			bursts := make([][]history.Event, len(valid)-5)
			for j := range bursts {
				for k := range n {
					bursts[j] = append(bursts[j], event(valid[j].User, valid[j+k].Item, last+1+int64(j*n+k)))
				}
				if j%2 == 1 {
					bursts[j] = append(bursts[j][1:], bursts[j][0])
				}
			}
			f := NewFeed(0)
			f.Add(held...)
			_, release := f.State("s", len(ids), func(raw string) (int32, bool) {
				id, ok := ids[raw]
				return id, ok
			})
			defer release()
			var spent [2]int64
			j := 0
			for b.Loop() {
				if j == len(bursts) {
					b.Fatalf("more iterations than the %d bursts", len(bursts))
				}
				start := cpuNanos(b)
				for _, e := range bursts[j] {
					f.Add(e)
				}
				spent[j%2] += cpuNanos(b) - start
				j++
			}
			b.ReportMetric(float64(spent[0])/float64((j+1)/2), "in-order-cpu-ns/burst")
			b.ReportMetric(float64(spent[1])/float64(j/2), "late-cpu-ns/burst")
		})
	}
}

// cpuNanos returns the CPU time the process has used, in nanoseconds.
func cpuNanos(b *testing.B) int64 {
	var ts unix.Timespec
	if err := unix.ClockGettime(unix.CLOCK_PROCESS_CPUTIME_ID, &ts); err != nil {
		b.Fatal(err)
	}
	return ts.Nano()
}

// BenchmarkFeedMemory takes 3,000,000 synthetic events into a feed with a
// state made by NewLive, as a gateway serving a bundle with a stream window
// holds them: 100,000 users with 28-byte IDs, 25,612 items with 10-byte IDs
// drawn from a Zipf law, in time order over 40 days, 10,000 at a time. It
// reports the live heap after a collection in MiB after 1, 2 and 3 million
// events, with no retention and with 10 days, and without one also in
// bytes per event.
func BenchmarkFeedMemory(b *testing.B) {
	const events, users, items, span = 3_000_000, 100_000, 25_612, 40 * 24 * time.Hour
	r := rand.New(rand.NewPCG(1, 0))
	zipf := rand.NewZipf(r, 1.1, 1, items-1)
	userIDs, itemIDs := make([]string, users), make([]string, items)
	for i := range userIDs {
		userIDs[i] = fmt.Sprintf("U%027d", i)
	}
	lookupIDs := make(map[string]int32, items)
	for i := range itemIDs {
		itemIDs[i] = fmt.Sprintf("B%09d", i)
		lookupIDs[itemIDs[i]] = int32(i + 1)
	}
	all := make([]history.Event, events)
	for i := range all {
		ts := 1 + int64(i)*span.Milliseconds()/events
		all[i] = event(userIDs[r.IntN(users)], itemIDs[zipf.Uint64()], ts)
	}
	heap := func() float64 {
		runtime.GC()
		var m runtime.MemStats
		runtime.ReadMemStats(&m)
		return float64(m.HeapAlloc)
	}
	for _, retention := range []time.Duration{0, 10 * 24 * time.Hour} {
		b.Run(fmt.Sprint("retention=", retention), func(b *testing.B) {
			for b.Loop() {
				base := heap()
				f := NewFeed(retention)
				_, release := f.State("s", items, func(raw string) (int32, bool) {
					id, ok := lookupIDs[raw]
					return id, ok
				})
				for i := 0; i < events; i += 10_000 {
					f.Add(all[i : i+10_000]...)
					if (i+10_000)%1_000_000 == 0 {
						b.ReportMetric((heap()-base)/(1<<20), fmt.Sprintf("MiB@%dM", (i+10_000)/1_000_000))
					}
				}
				if retention == 0 {
					b.ReportMetric((heap()-base)/events, "B/event")
				}
				release()
			}
		})
	}
}
