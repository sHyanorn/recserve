package fresh

import (
	"cmp"
	"errors"
	"fmt"
	"math"
	"math/rand/v2"
	"runtime"
	"slices"
	"strconv"
	"sync"
	"sync/atomic"
	"testing"
	"time"

	"github.com/sHyanorn/recserve/internal/history"
)

// randomEvents returns events of a few users in the order a feed takes them:
// mostly by time, one in five late, one in ten sent again.
func randomEvents(r *rand.Rand) []history.Event {
	users := 1 + r.IntN(4)
	evs := make([]history.Event, 20+r.IntN(120))
	for i := range evs {
		evs[i] = event(fmt.Sprint("u", r.IntN(users)), strconv.Itoa(1+r.IntN(testItems+1)), int64(r.IntN(60)))
	}
	slices.SortStableFunc(evs, func(a, b history.Event) int { return cmp.Compare(a.TS, b.TS) })
	for i := range evs {
		if r.IntN(5) == 0 {
			j := i + r.IntN(len(evs)-i)
			evs[i], evs[j] = evs[j], evs[i]
		}
	}
	for i := range evs {
		if r.IntN(10) == 0 {
			evs = slices.Insert(evs, i+1+r.IntN(len(evs)-i), evs[i])
		}
	}
	return evs
}

// checkBuild sends a feed random events with a retention of 0, 7 or 20, and
// asks it for a state after some of them. The build stands still in one of its
// lookups while more events come, which must not wait for it, a second bundle
// asks for the same state and another state is released; then it goes on beside
// the rest of the events. The first bundle releases the state as soon as it has
// it. The second's must hold at the end what a state built then holds, and read
// as it does, with no more events before the last drop than one held from the
// start. spoil, if not nil, changes what the feed keeps for the state each time
// it has taken an event while the build stands still. checkBuild returns how many events were
// taken then.
func checkBuild(seed uint64, cases int, spoil func(*change)) (meanwhile int, err error) {
	r := rand.New(rand.NewPCG(seed, 0))
	for c := range cases {
		sent := randomEvents(r)
		retention := []int64{0, 7, 20}[r.IntN(3)]
		f := NewFeed(time.Duration(retention) * time.Millisecond)
		f.piece = 1 + r.IntN(8)
		held, _ := f.State("held", testItems, lookup)
		_, releaseOld := f.State("old", testItems, lookup)

		begin := r.IntN(len(sent) / 2)
		f.Add(sent[:begin]...)
		var calls atomic.Int64
		stop := 1 + r.Int64N(int64(2*begin+1))
		still, goOn := make(chan struct{}), make(chan struct{})
		slow := func(raw string) (int32, bool) {
			if calls.Add(1) == stop {
				close(still)
				<-goOn
			}
			return lookup(raw)
		}
		building := true
		first, second := make(chan error, 1), make(chan *State, 1)
		go func() {
			var err error
			defer func() { first <- err; close(first) }()
			defer recovered(&err)
			_, release := f.State("new", testItems, slow)
			release()
		}()
		select {
		case <-still:
		case err := <-first: // fewer lookups than stop
			if err != nil {
				return meanwhile, err
			}
			close(goOn)
			building = false
		}
		go func() {
			s, _ := f.State("new", testItems, lookup)
			second <- s
		}()
		resume := r.IntN(len(sent) - begin)
		for i, e := range sent[begin:] {
			if building && i == resume {
				close(goOn)
				building = false
			}
			if !building {
				if err := func() (err error) {
					defer recovered(&err)
					f.Add(e)
					return nil
				}(); err != nil {
					return meanwhile, fmt.Errorf("case %d: %w", c, err)
				}
				continue
			}
			meanwhile++
			added := make(chan struct{})
			go func() {
				f.Add(e)
				releaseOld()
				close(added)
			}()
			select {
			case <-added:
			case <-time.After(10 * time.Second):
				close(goOn)
				return meanwhile, errors.New("an event waited for the build of a state")
			}
			if spoil != nil {
				f.mu.Lock()
				spoil(&f.states["new"].pending)
				f.mu.Unlock()
			}
		}
		if err := <-first; err != nil {
			return meanwhile, fmt.Errorf("case %d: %w", c, err)
		}
		got := <-second
		end, _ := f.State("end", testItems, lookup)

		oldest := f.forgotten()
		if g, h := got.events.before(oldest), held.events.before(oldest); g > h {
			return meanwhile, fmt.Errorf("case %d: %d events before the last drop, %d in a state held from the start", c, g, h)
		}
		got.forget(oldest) // the late events that both still hold
		held.forget(oldest)
		for _, s := range []struct {
			name  string
			state *State
		}{{"built while events came", got}, {"held from the start", held}} {
			g, w := content(s.state), content(end)
			for i := range w {
				if g[i] != w[i] {
					return meanwhile, fmt.Errorf("case %d, the state %s: %s; one built at the end has %s", c, s.name, g[i], w[i])
				}
			}
			for _, ts := range []int64{f.newest, f.newest + 1} {
				if err := compare(s.state, end, ts, cmp.Or(retention, 40)); err != nil {
					return meanwhile, fmt.Errorf("case %d, the state %s: %w", c, s.name, err)
				}
			}
		}
	}
	return meanwhile, nil
}

// recovered makes an error of the panic of a repair whose pair a broken variant
// lost.
func recovered(err *error) {
	if p := recover(); p != nil {
		*err = fmt.Errorf("panic: %v", p)
	}
}

// content returns what s holds, each part as text, the elements of a list that
// have one time in an order of their own.
func content(s *State) []string {
	list := func(l series) []stamped {
		return slices.SortedFunc(l.between(math.MinInt64, math.MaxInt64), func(a, b stamped) int {
			return cmp.Or(cmp.Compare(a.ts, b.ts), cmp.Compare(a.item, b.item), cmp.Compare(a.user, b.user))
		})
	}
	out := []string{fmt.Sprint("events ", list(s.events)), fmt.Sprint("first times ", s.first)}
	for i := range s.pairs {
		out = append(out, fmt.Sprint("item ", i, " times ", s.times[i]), fmt.Sprint("item ", i, " pairs ", list(s.pairs[i])),
			fmt.Sprint("item ", i, " ranking ", s.live.rows[i].count, s.live.rows[i].blocks))
	}
	return out
}

func TestStateBuiltWhileEventsCome(t *testing.T) {
	meanwhile, err := checkBuild(1, 300, nil)
	if err != nil {
		t.Fatal(err)
	}
	if meanwhile < 1000 {
		t.Errorf("%d events were taken while a build stood still, want at least 1000", meanwhile)
	}
}

// allocated returns the MiB that do allocates.
func allocated(do func()) uint64 {
	var from, to runtime.MemStats
	runtime.ReadMemStats(&from)
	do()
	runtime.ReadMemStats(&to)
	return (to.TotalAlloc - from.TotalAlloc) >> 20
}

// A late event moves its customer's later ones in their list, 3 MiB here, and
// does not copy the list, but once if a build or a count may be reading it.
func TestLateEventCopiesAListOnce(t *testing.T) {
	const long = 100_000
	f := NewFeed(0)
	evs := make([]history.Event, long)
	for i := range evs {
		evs[i] = event("u", "1", int64(i)*1000)
	}
	f.Add(evs...)
	late := int64(0)
	send := func() {
		for range 100 {
			late++
			f.Add(event("u", "2", (long/2)*1000+late))
		}
	}
	const most = 16 // MiB: one copy, and one growth of the list
	if n := allocated(send); n > most {
		t.Errorf("100 late events allocated %d MiB with nothing reading the list, want at most %d", n, most)
	}
	still, goOn, built := make(chan struct{}), make(chan struct{}), make(chan struct{})
	var calls atomic.Int64
	go func() {
		f.State("s", testItems, func(raw string) (int32, bool) {
			if calls.Add(1) == 1 {
				close(still)
				<-goOn
			}
			return lookup(raw)
		})
		close(built)
	}()
	<-still
	if n := allocated(send); n > most {
		t.Errorf("100 late events allocated %d MiB while a state is built, want at most %d", n, most)
	}
	close(goOn)
	<-built
	// Between reads the lists without the lock too: -race sees it if one is changed in place.
	counted := make(chan struct{})
	go func() {
		defer close(counted)
		for range 200 {
			f.Between(0, long*1000)
		}
	}()
	send()
	<-counted
}

// What came while a state was built is made in it a piece at a time, and an Add
// in between makes as many changes as it brings, so that the pieces are as many
// as they were when the state was built.
func TestCatchUpInPieces(t *testing.T) {
	f := NewFeed(0)
	f.piece = 10
	ts := int64(0)
	send := func(n int) {
		for range n {
			ts++
			f.Add(event("u", strconv.Itoa(1+int(ts)%testItems), ts), event("u", "1", ts-3)) // the second is late
		}
	}
	h := &held{lookup: lookup, built: make(chan struct{})}
	f.states["s"] = h
	s := f.build(testItems, lookup, nil, nil, math.MinInt64)
	send(20)
	left := h.pending.size()
	for left > 0 {
		f.catchUp(h, s)
		if left = max(0, left-10); h.pending.size() != left {
			t.Fatalf("%d changes left after a piece of 10, want %d", h.pending.size(), left)
		}
		if h.done != (left == 0) {
			t.Fatalf("done is %v with %d changes left", h.done, left)
		}
		send(7)
		if h.pending.size() != left {
			t.Fatalf("%d changes left after an Add, want the %d from before it", h.pending.size(), left)
		}
	}
	end, _ := f.State("end", testItems, lookup)
	if g, w := content(s), content(end); !slices.Equal(g, w) {
		t.Errorf("the state holds %v, one built at the end %v", g, w)
	}
}

// Events that come one after another without a pause do not keep a build from
// ending, however many each call to Add brings.
func TestStateReturnsUnderEndlessEvents(t *testing.T) {
	for _, batch := range []int{10, 1000} {
		f := NewFeed(0)
		f.piece = 4 * batch // fewer than come between two of them
		_, _ = f.State("held", testItems, lookup)
		stop := make(chan struct{})
		var senders sync.WaitGroup
		for u := range 8 {
			senders.Go(func() {
				for ts := int64(0); ; {
					evs := make([]history.Event, batch)
					for i := range evs {
						ts++
						evs[i] = event(fmt.Sprint("u", u, "-", ts/100), strconv.Itoa(1+int(ts)%testItems), ts)
					}
					select {
					case <-stop:
						return
					default:
						f.Add(evs...)
					}
				}
			})
		}
		time.Sleep(20 * time.Millisecond)
		built := make(chan struct{})
		go func() {
			f.State("new", testItems, lookup)
			close(built)
		}()
		select {
		case <-built:
		case <-time.After(4 * time.Second):
			t.Errorf("no state after 4 s of events, %d at a time", batch)
		}
		close(stop)
		senders.Wait()
		<-built
	}
}

// A build that panics, which the HTTP server survives, leaves no state behind:
// who waited for it, and who asks again, gets one of their own.
func TestStateAfterABuildThatPanics(t *testing.T) {
	f := NewFeed(0)
	f.Add(event("u", "1", 1), event("u", "2", 2))
	still, goOn := make(chan struct{}), make(chan struct{})
	go func() {
		defer func() { _ = recover() }() //nolint:errcheck // the panic is the test's own
		var calls atomic.Int64
		f.State("s", testItems, func(raw string) (int32, bool) {
			if calls.Add(1) == 1 { // the build's; a later one may be Add's
				close(still)
				<-goOn
				panic("a broken bundle")
			}
			return lookup(raw)
		})
	}()
	<-still
	states := make(chan *State, 2)
	ask := func() {
		s, _ := f.State("s", testItems, lookup)
		states <- s
	}
	go ask()
	time.Sleep(10 * time.Millisecond) // so that it waits for the build
	close(goOn)
	go ask()
	f.Add(event("u", "3", 3))
	for range 2 {
		select {
		case s := <-states:
			if got := s.Row(3, 4, 5); !slices.Equal(got, row(1, 1, 2, 1)) {
				t.Errorf("Row(3) = %v, want 1 and 2 once each", got)
			}
		case <-time.After(5 * time.Second):
			t.Fatal("a state is still waited for after its build panicked")
		}
	}
}

func TestBuildCheckCatchesBrokenVariants(t *testing.T) {
	for name, spoil := range map[string]func(*change){
		"loses the events":     func(c *change) { c.events = nil },
		"loses the repairs":    func(c *change) { c.repairs = nil },
		"loses the drop":       func(c *change) { c.drop = false },
		"takes an event twice": func(c *change) { c.events = append(c.events, c.events[max(0, len(c.events)-1):]...) },
	} {
		if _, err := checkBuild(1, 200, spoil); err == nil {
			t.Errorf("the check passed a feed that %s while a state is built", name)
		}
	}
}
