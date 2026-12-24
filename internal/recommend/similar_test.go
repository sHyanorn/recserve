package recommend

import (
	"cmp"
	"context"
	"errors"
	"fmt"
	"math"
	"math/rand/v2"
	"slices"
	"strings"
	"sync"
	"testing"
	"time"

	"github.com/sHyanorn/recserve/internal/bundle"
	"github.com/sHyanorn/recserve/internal/bundle/bundletest"
	"github.com/sHyanorn/recserve/internal/fresh"
	"github.com/sHyanorn/recserve/internal/history"
	"github.com/sHyanorn/recserve/internal/vec"
)

// naiveSimilar returns the items that go with req.Item by a plain reading of
// D100: the item's row of the bundle's co-occurrence table, then of the
// VectorTop items with the highest inner product with its vector those with
// the highest cosine, then best, the best sellers in order, each item once,
// without the asked item and the excluded ones.
func naiveSimilar(b *bundle.Bundle, req SimilarRequest, best []string) []Item {
	var out []Item
	add := func(raw, source string, score float64) {
		if len(out) == req.K || raw == req.Item || slices.Contains(req.Exclude, raw) || slices.ContainsFunc(out, func(it Item) bool { return it.ID == raw }) {
			return
		}
		out = append(out, Item{ID: raw, Score: score, Source: source})
	}
	asked := slices.Index(b.IDs, req.Item)
	for r, id := range b.Cooc[asked*bundle.CoocWidth : (asked+1)*bundle.CoocWidth] {
		if id == 0 {
			break
		}
		add(b.IDs[id], SourceCooc, 1/float64(r+1))
	}
	norm := func(id int) float64 {
		row := b.Vectors.Row(int32(id))
		return math.Sqrt(vec.Dot(row, row))
	}
	if norm(asked) > 0 {
		var near []vec.Hit
		for id := 1; id < len(b.IDs); id++ {
			if norm(id) > 0 && id != asked && !slices.Contains(req.Exclude, b.IDs[id]) {
				near = append(near, vec.Hit{ID: int32(id), Score: vec.Dot(b.Vectors.Row(int32(asked)), b.Vectors.Row(int32(id)))})
			}
		}
		best := func(a, b vec.Hit) int { return cmp.Or(cmp.Compare(b.Score, a.Score), cmp.Compare(a.ID, b.ID)) }
		slices.SortFunc(near, best)
		near = near[:min(VectorTop, len(near))]
		for i := range near {
			near[i].Score /= norm(asked) * norm(int(near[i].ID))
		}
		slices.SortFunc(near, best)
		for _, h := range near {
			add(b.IDs[h.ID], SourceVector, h.Score)
		}
	}
	for r, raw := range best {
		add(raw, SourcePopular, 1/float64(r+1))
	}
	return out
}

// customers returns the number of users with an event of sold in [from, to) on
// each of n items, by a plain count.
func customers(sold []fresh.Event, n int, from, to int64) []int {
	count, seen := make([]int, n), map[string]bool{}
	for _, e := range sold {
		if k := fmt.Sprint(e.User, e.Item); from <= e.TS && e.TS < to && !seen[k] {
			seen[k] = true
			count[e.Item]++
		}
	}
	return count
}

// checkSimilar returns the first answer to a random request that is not
// naiveSimilar's, over random bundles, half of them with a stream state,
// whose window's best sellers, counted plainly here, come before the bundle's. It fails unless
// answers hold items of every source.
func checkSimilar(seed uint64, cases int, broken bool) error {
	r := rand.New(rand.NewPCG(seed, 0))
	sources := map[string]int{}
	for c := range cases {
		n := 2 + r.IntN(40)
		if c%8 == 0 { // more items on the asked one's side than VectorTop
			n = 4*VectorTop + r.IntN(100)
		}
		p, err := randomPipeline(r, n, 1)
		if err != nil {
			return err
		}
		p.skipSeenFilter = broken
		b := p.Bundle
		const w = 20
		var sold []fresh.Event
		if c%2 == 0 {
			for range 60 {
				sold = append(sold, fresh.Event{Item: int32(1 + r.IntN(b.ItemCount)), User: uint32(r.IntN(5)), TS: int64(r.IntN(100))})
			}
			p.Fresh, p.FreshWindow = fresh.New(b.ItemCount), w
			p.Fresh.Add(sold...)
		}
		for range 10 {
			req := SimilarRequest{Item: b.IDs[1+r.IntN(b.ItemCount)], K: 1 + r.IntN(MaxK), TS: int64(1 + r.IntN(110)),
				Exclude: []string{b.IDs[1+r.IntN(b.ItemCount)], b.IDs[1+r.IntN(b.ItemCount)], "unknown"}}
			var best []string
			if p.Fresh != nil {
				count := customers(sold, len(b.IDs), req.TS-w, req.TS)
				for most := slices.Max(count); most > 0; most-- {
					for id, k := range count {
						if k == most {
							best = append(best, b.IDs[id])
						}
					}
				}
			}
			empty := p.Fresh != nil && len(best) == 0
			for _, id := range b.Popular {
				best = append(best, b.IDs[id])
			}
			want := naiveSimilar(b, req, best)
			got, err := p.Similar(context.Background(), req)
			if err != nil {
				return err
			}
			if !slices.Equal(got.Items, want) {
				return fmt.Errorf("case %d, %+v: %v, want %v", c, req, got.Items, want)
			}
			asked := slices.IndexFunc(want, func(it Item) bool { return it.Source == SourcePopular }) >= 0 || len(want) < req.K
			if slices.Contains(got.Degraded, StreamWindowEmpty) != (empty && asked) || len(got.Degraded) > 1 {
				return fmt.Errorf("case %d, %+v: degraded %v, the window empty %v and asked for %v", c, req, got.Degraded, empty, asked)
			}
			for _, it := range got.Items {
				sources[it.Source]++
			}
		}
	}
	if sources[SourceCooc] == 0 || sources[SourceVector] == 0 || sources[SourcePopular] == 0 {
		return fmt.Errorf("the answers hold %v, want items of every source", sources)
	}
	return nil
}

func TestProperty14Similar(t *testing.T) {
	if err := checkSimilar(1, 400, false); err != nil {
		t.Fatal(err)
	}
}

func TestProperty14CatchesBrokenVariant(t *testing.T) {
	if err := checkSimilar(1, 400, true); err == nil {
		t.Fatal("the check passed a pipeline without the seen filter")
	}
}

// similarBundle has the items a to f: a goes with b and c in the table; d is
// nearest to a by cosine and e by inner product; f has neither partners nor
// a vector. e, then f, are its popular items.
func similarBundle(t *testing.T) *bundle.Bundle {
	cooc := make([]int32, 7*bundle.CoocWidth)
	copy(cooc[bundle.CoocWidth:], []int32{2, 3})
	return bundle.New(bundle.Manifest{ModelVersion: "s1", ItemCount: 6, Dim: 2, MaxSeqLen: 5}, []string{"", "a", "b", "c", "d", "e", "f"},
		matrix(t, 2, []float32{0, 0, 1, 0, 0, 1, -1, 1, 1, 0.5, 4, 5, 0, 0}), cooc, bundletest.Counts(cooc), []int32{5, 6})
}

func similarIDs(items []Item) string {
	var out []string
	for _, it := range items {
		out = append(out, it.ID+":"+it.Source)
	}
	return strings.Join(out, " ")
}

// An answer runs no stage it does not need: the co-occurrence row alone
// needs neither a shard nor the best sellers, and coverage is then nil. An
// item without partners gets the vectors' items, one without a vector as
// well the best sellers.
func TestSimilarSources(t *testing.T) {
	p := newPipeline(t, similarBundle(t), history.NewMemory(0))
	var stages []string
	var mu sync.Mutex
	p.stall = func(_ context.Context, stage string, _ int) error {
		mu.Lock()
		defer mu.Unlock()
		if !slices.Contains(stages, stage) {
			stages = append(stages, stage)
		}
		return nil
	}
	for _, c := range []struct {
		item, want string
		k          int
		exclude    []string
		stages     []string
		searched   bool
	}{
		{"a", "b:cooc c:cooc", 2, nil, nil, false},
		{"a", "b:cooc c:cooc d:vector", 3, nil, []string{stageVector}, true},
		{"a", "c:cooc e:vector", 2, []string{"b", "d", "nothing"}, []string{stageVector}, true},
		{"a", "b:cooc c:cooc d:vector e:vector f:popular", 9, nil, []string{stageVector, stagePopular}, true},
		{"b", "e:vector c:vector", 2, nil, []string{stageVector}, true},
		{"f", "e:popular", 9, nil, []string{stagePopular}, false},
	} {
		stages = nil
		resp, err := p.Similar(context.Background(), SimilarRequest{Item: c.item, K: c.k, TS: 5, Exclude: c.exclude})
		if err != nil {
			t.Fatal(err)
		}
		if got := similarIDs(resp.Items); got != c.want || !slices.Equal(stages, c.stages) || (resp.Coverage != nil) != c.searched || resp.ModelVersion != "s1" {
			t.Errorf("%s, k %d without %v: %s after stages %v, coverage %v; want %s after %v", c.item, c.k, c.exclude, got, stages, resp.Coverage, c.want, c.stages)
		}
	}
	// A window without an event gives way to the bundle's list, and says so.
	p.Fresh, p.FreshWindow = fresh.New(6), 10
	resp, err := p.Similar(context.Background(), SimilarRequest{Item: "f", K: 1, TS: 5})
	if err != nil {
		t.Fatal(err)
	}
	if got := similarIDs(resp.Items); got != "e:popular" || !slices.Equal(resp.Degraded, []string{StreamWindowEmpty}) {
		t.Errorf("with an empty window: %s, degraded %v", got, resp.Degraded)
	}
}

// An item that the bundle does not know is an error of its own, whatever
// is excluded, and k is bounded.
func TestSimilarRefuses(t *testing.T) {
	p := newPipeline(t, similarBundle(t), history.NewMemory(0))
	if _, err := p.Similar(context.Background(), SimilarRequest{Item: "zz", K: 1, TS: 5}); !errors.Is(err, ErrUnknownItem) || !strings.Contains(err.Error(), `"zz"`) || !strings.Contains(err.Error(), "s1") {
		t.Errorf("an unknown item: %v; want ErrUnknownItem with the item and the bundle", err)
	}
	for _, k := range []int{0, MaxK + 1} {
		if _, err := p.Similar(context.Background(), SimilarRequest{Item: "a", K: k, TS: 5}); err == nil || errors.Is(err, ErrUnknownItem) {
			t.Errorf("k %d: %v", k, err)
		}
	}
}

// A stage that fails or runs out of time is reported and leaves its places
// to the next source, as in a recommendation; a caller that leaves gets an
// error.
func TestSimilarDegraded(t *testing.T) {
	for _, c := range []struct {
		faults []stageFault
		want   string
		reason []string
	}{
		{[]stageFault{{stageVector, -1, true}}, "b:cooc c:cooc e:popular f:popular", []string{VectorTimeout}},
		{[]stageFault{{stageVector, -1, false}}, "b:cooc c:cooc e:popular f:popular", []string{VectorError}},
		{[]stageFault{{stagePopular, -1, true}}, "b:cooc c:cooc d:vector e:vector", []string{PopularTimeout}},
		{[]stageFault{{stageVector, -1, true}, {stagePopular, -1, false}}, "b:cooc c:cooc", []string{VectorTimeout, PopularError}},
	} {
		p := newPipeline(t, similarBundle(t), history.NewMemory(0))
		p.stall = (&fault{faults: c.faults}).stall
		p.Cache = memoryCache()
		for range 2 { // a degraded answer is not stored
			resp, err := p.Similar(context.Background(), SimilarRequest{Item: "a", K: 9, TS: 5})
			if err != nil {
				t.Fatal(err)
			}
			if got := similarIDs(resp.Items); got != c.want || !slices.Equal(resp.Degraded, c.reason) || *resp.Cached {
				t.Errorf("%v: %s, degraded %v, cached %v; want %s, %v, not cached", c.faults, got, resp.Degraded, *resp.Cached, c.want, c.reason)
			}
		}
	}
	p := newPipeline(t, similarBundle(t), history.NewMemory(0))
	p.Budgets = Budgets{Shard: time.Millisecond}
	p.stall = func(ctx context.Context, _ string, _ int) error { <-ctx.Done(); return ctx.Err() }
	req := SimilarRequest{Item: "b", K: 1, TS: 5, Exclude: []string{"e", "f"}}
	ctx, cancel := context.WithTimeout(context.Background(), 20*time.Millisecond)
	defer cancel()
	if _, err := p.Similar(ctx, req); !errors.Is(err, context.DeadlineExceeded) { // the best sellers have no budget here
		t.Errorf("past the caller's deadline: %v", err)
	}
	p.Budgets.Retrieval = 2 * time.Millisecond
	resp, err := p.Similar(context.Background(), req)
	if err != nil || !slices.Equal(resp.Degraded, []string{VectorTimeout, PopularTimeout}) || len(resp.Items) != 0 {
		t.Errorf("past its budgets: %+v, %v; want nothing, and both timeouts", resp, err)
	}
}

// The cache keeps items, k, exclusions and versions apart, takes the
// exclusions as a set, and shares no entry with a recommendation. An answer
// from the co-occurrence row alone asks no cache. One that holds best
// sellers of the stream's window depends on the request's time and is not
// stored.
func TestSimilarCache(t *testing.T) {
	p := newPipeline(t, similarBundle(t), history.NewMemory(0))
	p.Cache = memoryCache()
	ask := func(p *Pipeline, req SimilarRequest) Response {
		t.Helper()
		resp, err := p.Similar(context.Background(), req)
		if err != nil {
			t.Fatal(err)
		}
		return resp
	}
	other := similarBundle(t)
	other.ModelVersion = "s2"
	q := newPipeline(t, other, p.History)
	q.Cache = p.Cache
	base := SimilarRequest{Item: "a", K: 4, TS: 5, Exclude: []string{"b", "f"}}
	for i, c := range []struct {
		p   *Pipeline
		req SimilarRequest
		hit bool
	}{
		{p, base, false},
		{p, base, true},
		{p, SimilarRequest{Item: "a", K: 4, TS: 9, Exclude: []string{"f", "b", "f"}}, true}, // the time decides nothing here
		{p, SimilarRequest{Item: "b", K: 4, TS: 5, Exclude: []string{"b", "f"}}, false},
		{p, SimilarRequest{Item: "a", K: 5, TS: 5, Exclude: []string{"b", "f"}}, false},
		{p, SimilarRequest{Item: "a", K: 4, TS: 5, Exclude: []string{"b"}}, false},
		{q, base, false},
	} {
		resp := ask(c.p, c.req)
		if resp.Cached == nil || *resp.Cached != c.hit || resp.ModelVersion != c.p.Bundle.ModelVersion {
			t.Fatalf("request %d: cached %v, version %s; want %v, %s", i, resp.Cached, resp.ModelVersion, c.hit, c.p.Bundle.ModelVersion)
		}
		bare := *c.p
		bare.Cache = nil
		if want := ask(&bare, c.req); !slices.Equal(resp.Items, want.Items) {
			t.Fatalf("request %d: %v, without the cache %v", i, resp.Items, want.Items)
		}
	}
	if resp := ask(p, SimilarRequest{Item: "a", K: 2, TS: 5}); resp.Cached != nil {
		t.Errorf("the row alone: cached %v, want no lookup", *resp.Cached)
	}
	if resp, err := p.Recommend(context.Background(), Request{User: "a", K: 4, TS: 5, Exclude: base.Exclude}); err != nil || *resp.Cached {
		t.Errorf("a recommendation to a user named as the item: %+v, %v; want a miss", resp, err)
	}
	p.Fresh, p.FreshWindow = fresh.New(6), 10
	p.Fresh.Add(fresh.Event{Item: 2, TS: 1}, fresh.Event{Item: 3, TS: 12})
	for ts, want := range map[int64]string{5: "b:popular", 13: "c:popular"} {
		for range 2 {
			if resp := ask(p, SimilarRequest{Item: "f", K: 1, TS: ts}); similarIDs(resp.Items) != want || *resp.Cached {
				t.Errorf("at %d: %s, cached %v; want %s, computed", ts, similarIDs(resp.Items), *resp.Cached, want)
			}
		}
	}
}

// Two requests for one item at the same time, but with other times of their
// own, each get the best sellers of theirs.
func TestSimilarTogetherAtOtherTimes(t *testing.T) {
	p := newPipeline(t, similarBundle(t), history.NewMemory(0))
	p.Cache = memoryCache()
	p.Fresh, p.FreshWindow = fresh.New(6), 10
	p.Fresh.Add(fresh.Event{Item: 2, TS: 1}, fresh.Event{Item: 3, TS: 12})
	var joined sync.WaitGroup
	joined.Add(2)
	p.join = joined.Done
	p.stall = func(context.Context, string, int) error { joined.Wait(); return nil }
	var wg sync.WaitGroup
	for ts, want := range map[int64]string{5: "b:popular", 13: "c:popular"} {
		wg.Go(func() {
			resp, err := p.Similar(context.Background(), SimilarRequest{Item: "f", K: 1, TS: ts})
			if err != nil || similarIDs(resp.Items) != want {
				t.Errorf("at %d: %s, %v; want %s", ts, similarIDs(resp.Items), err, want)
			}
		})
	}
	wg.Wait()
}

// While bundles swap, each answer is wholly that of the version it names,
// and an item is unknown only to a version that lacks it.
func TestSimilarAcrossSwap(t *testing.T) {
	st := newSwapTest(t, nil, "")
	var wg sync.WaitGroup
	seen := make([]map[string]int, 4)
	for w := range seen {
		seen[w] = map[string]int{}
		wg.Go(func() {
			r := rand.New(rand.NewPCG(14, uint64(w)))
			for range 3000 {
				req := SimilarRequest{Item: fmt.Sprint("i", 1+r.IntN(swapRaw)), K: 1 + r.IntN(20), TS: 50, Exclude: []string{fmt.Sprint("i", 1+r.IntN(swapRaw))}}
				resp, err := st.live.Similar(context.Background(), req)
				if errors.Is(err, ErrUnknownItem) {
					_, inA := st.refs["a"].Bundle.Lookup(req.Item)
					_, inB := st.refs["b"].Bundle.Lookup(req.Item)
					if inA && inB {
						t.Errorf("%v, which both versions hold", err)
					}
					seen[w]["unknown"]++
					continue
				}
				if err != nil {
					t.Error(err)
					return
				}
				want, err := st.refs[resp.ModelVersion].Similar(context.Background(), req)
				if err != nil || !slices.Equal(resp.Items, want.Items) {
					t.Errorf("version %s, %+v: %v, want %v, %v", resp.ModelVersion, req, resp.Items, want.Items, err)
					return
				}
				seen[w][resp.ModelVersion]++
			}
		})
	}
	done := make(chan struct{})
	go func() { wg.Wait(); close(done) }()
	for next := "b"; ; {
		if _, err := st.live.Swap(st.prepare(next)); err != nil {
			t.Error(err)
		}
		next = string('a' + 'b' - next[0])
		select {
		case <-done:
		default:
			continue
		}
		break
	}
	total := map[string]int{}
	for _, s := range seen {
		for k, n := range s {
			total[k] += n
		}
	}
	if total["a"] == 0 || total["b"] == 0 || total["unknown"] == 0 {
		t.Errorf("%v answers, want some from each version and some of unknown items", total)
	}
}
