package stock

import (
	"context"
	"errors"
	"fmt"
	"io"
	"log/slog"
	"math/rand/v2"
	"slices"
	"strings"
	"sync"
	"testing"
	"time"

	"github.com/prometheus/client_golang/prometheus/testutil"
	"github.com/valkey-io/valkey-go"

	"github.com/sHyanorn/recserve/internal/infratest"
	"github.com/sHyanorn/recserve/internal/valkeyclient"
)

// gateways returns n lists on the test server under one key of their own, each
// with a client of its own, as n gateways have them.
func gateways(t *testing.T, n int) []*Stock {
	t.Helper()
	addr, key := infratest.ValkeyAddr(t), fmt.Sprintf("test-out-of-stock-%016x", rand.Uint64())
	out := make([]*Stock, n)
	for i := range out {
		out[i] = New(infratest.ValkeyClient(t, addr))
		out[i].key = key
	}
	t.Cleanup(func() { del(t, out[0]) })
	return out
}

func del(t *testing.T, s *Stock) {
	t.Helper()
	ctx := context.Background()
	if err := s.c.Do(ctx, func(c valkey.Client) error { return c.Do(ctx, c.B().Del().Key(s.key).Build()).Error() }); err != nil {
		t.Error(err)
	}
}

func read(t *testing.T, s *Stock) *List {
	t.Helper()
	if err := s.Read(context.Background()); err != nil {
		t.Fatal(err)
	}
	l, current := s.List()
	if !current {
		t.Fatal("the list just read is not current")
	}
	return l
}

func want(t *testing.T, s *Stock, items ...string) {
	t.Helper()
	if l, _ := s.List(); !slices.Equal(l.Items, items) {
		t.Fatalf("the list holds %q, want %q", l.Items, items)
	}
}

// A change replaces the list or adds and takes away items, in this process or
// on the server; a list that would be too long changes nothing.
func TestChanges(t *testing.T) {
	ctx := context.Background()
	for name, s := range map[string]func(*testing.T) *Stock{
		"memory": func(*testing.T) *Stock { return New(nil) },
		"valkey": func(t *testing.T) *Stock { return gateways(t, 1)[0] },
	} {
		t.Run(name, func(t *testing.T) {
			s := s(t)
			if err := testutil.CollectAndCompare(s, strings.NewReader("# HELP recserve_out_of_stock_items Items of the list of items out of stock, which every answer leaves out, as this gateway knows it (D112).\n# TYPE recserve_out_of_stock_items gauge\nrecserve_out_of_stock_items 0\n")); err != nil {
				t.Errorf("a list never set: %v", err)
			}
			if _, _, err := s.Replace(ctx, []string{"b", "a", "b", "ü\n\"x"}); err != nil {
				t.Fatal(err)
			}
			want(t, s, "a", "b", "ü\n\"x")
			before := time.Now()
			was, is, err := s.Update(ctx, []string{"c", "a"}, []string{"b", "nothing"})
			if err != nil || len(was.Items) != 3 || len(is.Items) != 3 {
				t.Fatalf("from %+v to %+v, %v", was, is, err)
			}
			want(t, s, "a", "c", "ü\n\"x")
			if _, _, err := s.Update(ctx, make([]string, 0), nil); err != nil {
				t.Fatal(err)
			}
			if n := testutil.CollectAndCount(s); n != 2 || s.cur.Load().Changed < before.UnixMilli() {
				t.Errorf("%d metrics, changed at %d, want 2 and after %d", n, s.cur.Load().Changed, before.UnixMilli())
			}
			many := make([]string, Max+1)
			for i := range many {
				many[i] = fmt.Sprint(i)
			}
			if _, _, err := s.Replace(ctx, many); !errors.Is(err, ErrTooMany) {
				t.Errorf("a list of %d items: %v", len(many), err)
			}
			want(t, s, "a", "c", "ü\n\"x")
			if _, _, err := s.Replace(ctx, many[:Max]); err != nil {
				t.Errorf("a list of %d items: %v", Max, err)
			}
			if _, is, err := s.Replace(ctx, []string{}); err != nil || is.Digest != "" {
				t.Errorf("the empty list: %+v, %v", is, err)
			}
		})
	}
}

// Every gateway holds a change after its next read, a gateway started later
// too, and changes that gateways make at the same time are all kept.
func TestGatewaysShareTheList(t *testing.T) {
	ctx := context.Background()
	g := gateways(t, 3)
	if l := read(t, g[1]); l.Changed != 0 {
		t.Fatalf("a list never set: %+v", l)
	}
	if _, _, err := g[0].Replace(ctx, []string{"a"}); err != nil {
		t.Fatal(err)
	}
	if l := read(t, g[1]); !slices.Equal(l.Items, []string{"a"}) || l.Digest != g[0].cur.Load().Digest || l.Changed != g[0].cur.Load().Changed {
		t.Fatalf("read %+v, changed %+v", l, g[0].cur.Load())
	}
	var all []string
	var wg sync.WaitGroup
	for i := range 60 {
		item := fmt.Sprintf("i%02d", i)
		all = append(all, item)
		wg.Go(func() {
			if _, _, err := g[i%3].Update(ctx, []string{item}, []string{"a"}); err != nil {
				t.Error(err)
			}
		})
	}
	wg.Wait()
	for i, s := range g {
		if l := read(t, s); !slices.Equal(l.Items, all) {
			t.Errorf("gateway %d: %d items, want the %d of all changes: %q", i, len(l.Items), len(all), l.Items)
		}
	}
}

// A server that has lost the last change, started again from an older snapshot
// or none, gets it back from a gateway that holds it, and a change made after
// it by a gateway whose clock is behind stays.
func TestLostChangeIsGivenBack(t *testing.T) {
	ctx := context.Background()
	lose := func(t *testing.T, s *Stock) {
		older, err := newList([]string{"old"}, 5)
		if err != nil {
			t.Fatal(err)
		}
		del(t, s)
		if won, err := s.put(ctx, "", older); !won || err != nil {
			t.Fatal(won, err)
		}
	}
	g := gateways(t, 2)
	if _, _, err := g[0].Replace(ctx, []string{"new"}); err != nil {
		t.Fatal(err)
	}
	for _, lose := range []func(*testing.T, *Stock){lose, del} {
		lose(t, g[0])
		read(t, g[0])
		want(t, g[0], "new")
		read(t, g[1])
		want(t, g[1], "new")
	}
	ahead, err := newList([]string{"new"}, time.Now().Add(time.Hour).UnixMilli())
	if err != nil {
		t.Fatal(err)
	}
	if won, err := g[0].put(ctx, g[0].cur.Load().rev(), ahead); !won || err != nil {
		t.Fatal(won, err)
	}
	read(t, g[0])
	if _, _, err := g[1].Replace(ctx, []string{"newer"}); err != nil {
		t.Fatal(err)
	}
	read(t, g[0])
	want(t, g[0], "newer")
	g[0].noGiveBack = true
	lose(t, g[0])
	read(t, g[0])
	want(t, g[0], "old")
}

// A list counts as current for stale after its last read, and not at all
// before the first; Follow reads it, and says in the log when it cannot.
func TestCurrent(t *testing.T) {
	if _, current := New(nil).List(); !current {
		t.Error("a list in this process is not current")
	}
	c, err := valkeyclient.Open("127.0.0.1:1")
	if err != nil {
		t.Fatal(err)
	}
	t.Cleanup(c.Close)
	down := New(c)
	if _, _, err := down.Replace(context.Background(), []string{"a"}); !errors.Is(err, valkeyclient.ErrNoConnection) {
		t.Errorf("a change without a server: %v", err)
	}
	if l, current := down.List(); current || len(l.Items) > 0 {
		t.Errorf("without a server: %+v, current %v", l, current)
	}
	g := gateways(t, 2)
	ctx, cancel := context.WithCancel(context.Background())
	var wg sync.WaitGroup
	wg.Go(func() { g[1].Follow(ctx, slog.New(slog.NewTextHandler(io.Discard, nil))) })
	defer wg.Wait()
	defer cancel()
	if _, _, err := g[0].Replace(ctx, []string{"a"}); err != nil {
		t.Fatal(err)
	}
	for end := time.Now().Add(3 * every); ; time.Sleep(10 * time.Millisecond) {
		if l, current := g[1].List(); current && slices.Equal(l.Items, []string{"a"}) {
			break
		}
		if time.Now().After(end) {
			t.Fatal("Follow has not read the change")
		}
	}
	past := time.Now().Add(-stale)
	g[0].read.Store(&past)
	if _, current := g[0].List(); current {
		t.Errorf("current %v after the last read", stale)
	}
}
