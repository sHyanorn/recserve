package recommend

import (
	"context"
	"errors"
	"fmt"
	"maps"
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
)

// naiveSimilar returns the items that go with req.Item by a plain reading of
// D415 and D441: the item's row of the bundle's table for item pages, if it
// has one, then best, the best sellers of its category and those of the shop in
// order, each item once, without the asked item and the excluded ones.
func naiveSimilar(b *bundle.Bundle, req SimilarRequest, best []string) []Item {
	var out []Item
	add := func(raw, source string, score float64) {
		if len(out) == req.K || raw == req.Item || slices.Contains(req.Exclude, raw) || slices.ContainsFunc(out, func(it Item) bool { return it.ID == raw }) {
			return
		}
		out = append(out, Item{ID: raw, Score: score, Source: source})
	}
	asked := slices.Index(b.IDs, req.Item)
	for r, id := range b.Similar[min(len(b.Similar), asked*bundle.CoocWidth):min(len(b.Similar), (asked+1)*bundle.CoocWidth)] {
		if id == 0 {
			break
		}
		add(b.IDs[id], SourceCooc, 1/float64(r+1))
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

// naiveSellers returns the items with at least Sellers customers in a window,
// the most first, then the lists, each item once.
func naiveSellers(count []int, lists ...[]int32) []int32 {
	var best []int32
	for most := slices.Max(count); most >= Sellers; most-- {
		for id, k := range count {
			if k == most {
				best = append(best, int32(id))
			}
		}
	}
	for _, id := range slices.Concat(lists...) {
		if !slices.Contains(best, id) {
			best = append(best, id)
		}
	}
	return best
}

// naiveNarrowest returns the category with the fewest items of those that hold
// the item and one that is not in gone (D433), of equals the first by name, and
// nil if there is none.
func naiveNarrowest(b *bundle.Bundle, item int32, gone []string) *bundle.Category {
	var least *bundle.Category
	for _, name := range slices.Sorted(maps.Keys(b.Categories)) {
		if c := b.Categories[name]; slices.Contains(c.IDs, item) && slices.ContainsFunc(c.IDs, func(id int32) bool { return !slices.Contains(gone, b.IDs[id]) }) && (least == nil || len(c.IDs) < len(least.IDs)) {
			least = c
		}
	}
	return least
}

// checkSimilar returns the first answer to a random request that is not
// naiveSimilar's, over random bundles, half of them with a stream state,
// whose window's best sellers, counted plainly here, come before the bundle's,
// and two in three with categories. It fails unless answers hold items of
// every source and of a category before the whole shop's.
func checkSimilar(seed uint64, cases int, broken bool) error {
	r := rand.New(rand.NewPCG(seed, 0))
	sources := map[string]int{}
	for c := range cases {
		p, err := randomPipeline(r, 2+r.IntN(40), 1)
		if err != nil {
			return err
		}
		p.skipSeenFilter = broken
		b := p.Bundle
		if c%3 > 0 {
			someCategories(r, b)
		}
		if c%4 > 0 { // a bundle of before 0.6.0 has no table for item pages
			b.Similar = make([]int32, len(b.Cooc))
			for i := 1; i <= b.ItemCount; i++ {
				for j := range r.IntN(8) {
					b.Similar[i*bundle.CoocWidth+j] = int32(1 + r.IntN(b.ItemCount))
				}
			}
		}
		const w = 20
		var sold []fresh.Event
		if c%2 == 0 {
			for range 240 {
				sold = append(sold, fresh.Event{Item: int32(1 + r.IntN(b.ItemCount)), User: uint32(r.IntN(12)), TS: int64(r.IntN(100))})
			}
			p.Fresh, p.FreshWindow = fresh.New(b.ItemCount), w
			p.Fresh.Add(sold...)
		}
		for range 10 {
			req := SimilarRequest{Item: b.IDs[1+r.IntN(b.ItemCount)], K: 1 + r.IntN(MaxK), TS: int64(1 + r.IntN(110)),
				Exclude: []string{b.IDs[1+r.IntN(b.ItemCount)], b.IDs[1+r.IntN(b.ItemCount)], "unknown"}}
			count := customers(sold, len(b.IDs), req.TS-w, req.TS)
			empty := p.Fresh != nil && slices.Max(count) == 0
			var best []string
			gone := append([]string{req.Item}, req.Exclude...)
			for _, it := range naiveSimilar(b, req, nil) {
				gone = append(gone, it.ID)
			}
			if in := naiveNarrowest(b, int32(slices.Index(b.IDs, req.Item)), gone); in != nil {
				for _, id := range naiveSellers(count, b.Popular, in.Best) {
					if slices.Contains(in.IDs, id) {
						best = append(best, b.IDs[id])
					}
				}
			}
			shop := naiveSellers(count, b.Popular)
			for _, id := range shop {
				best = append(best, b.IDs[id])
			}
			want := naiveSimilar(b, req, best)
			if !slices.Equal(want, naiveSimilar(b, req, best[len(best)-len(shop):])) {
				sources["category"]++
			}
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
	if sources[SourceCooc] == 0 || sources[SourcePopular] == 0 || sources["category"] < 1000 {
		return fmt.Errorf("the answers hold %v, want items of every source, and 1,000 answers that a category changes", sources)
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

// similarBundle has the items a to f: a page of a may show b and c, and no
// other page has a row. What /v1/recommend reads says that a goes with d, and
// e is nearest to it, which too few customers may stand behind. e, then f, are
// its popular items.
func similarBundle(t *testing.T) *bundle.Bundle {
	cooc := make([]int32, 7*bundle.CoocWidth)
	copy(cooc[bundle.CoocWidth:], []int32{4})
	b := bundle.New(bundle.Manifest{ModelVersion: "s1", ItemCount: 6, Dim: 2, MaxSeqLen: 5}, []string{"", "a", "b", "c", "d", "e", "f"},
		matrix(t, 2, []float32{0, 0, 1, 0, 0, 1, -1, 1, 1, 0.5, 4, 0, 0, 0}), cooc, bundletest.Counts(cooc), []int32{5, 6})
	b.Similar = make([]int32, 7*bundle.CoocWidth)
	copy(b.Similar[bundle.CoocWidth:], []int32{2, 3})
	return b
}

func similarIDs(items []Item) string {
	var out []string
	for _, it := range items {
		out = append(out, it.ID+":"+it.Source)
	}
	return strings.Join(out, " ")
}

// The row alone needs no best sellers, and nothing but the row and the best
// sellers is in an answer: no pair of the co-occurrence table, no near vector.
// A bundle built before the table for item pages answers with the best sellers
// alone.
func TestSimilarSources(t *testing.T) {
	p := newPipeline(t, similarBundle(t), history.NewMemory(0))
	old := similarBundle(t)
	old.Similar = nil
	before := newPipeline(t, old, history.NewMemory(0))
	var stages []string
	stall := func(_ context.Context, stage string, _ int) error { stages = append(stages, stage); return nil }
	p.stall, before.stall = stall, stall
	for _, c := range []struct {
		p          *Pipeline
		item, want string
		k          int
		exclude    []string
		stages     []string
	}{
		{p, "a", "b:cooc c:cooc", 2, nil, nil},
		{p, "a", "b:cooc c:cooc e:popular", 3, nil, []string{stagePopular}},
		{p, "a", "c:cooc f:popular", 9, []string{"b", "e", "nothing"}, []string{stagePopular}},
		{p, "b", "e:popular f:popular", 9, nil, []string{stagePopular}},
		{p, "f", "e:popular", 9, nil, []string{stagePopular}},
		{before, "a", "e:popular f:popular", 9, nil, []string{stagePopular}},
	} {
		stages = nil
		resp, err := c.p.Similar(context.Background(), SimilarRequest{Item: c.item, K: c.k, TS: 5, Exclude: c.exclude})
		if err != nil {
			t.Fatal(err)
		}
		if got := similarIDs(resp.Items); got != c.want || !slices.Equal(stages, c.stages) || resp.ModelVersion != "s1" {
			t.Errorf("%s, k %d without %v, old bundle %v: %s after stages %v; want %s after %v", c.item, c.k, c.exclude, c.p == before, got, stages, c.want, c.stages)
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

// If the best sellers fail or run out of time, the row is the answer and the
// reason is reported; a caller that leaves gets an error.
func TestSimilarDegraded(t *testing.T) {
	req := SimilarRequest{Item: "a", K: 9, TS: 5}
	for timeout, reason := range map[bool]string{true: PopularTimeout, false: PopularError} {
		p := newPipeline(t, similarBundle(t), history.NewMemory(0))
		p.stall = (&fault{faults: []stageFault{{stagePopular, -1, timeout}}}).stall
		resp, err := p.Similar(context.Background(), req)
		if err != nil {
			t.Fatal(err)
		}
		if got := similarIDs(resp.Items); got != "b:cooc c:cooc" || !slices.Equal(resp.Degraded, []string{reason}) {
			t.Errorf("%s: %s, degraded %v", reason, got, resp.Degraded)
		}
	}
	p := newPipeline(t, similarBundle(t), history.NewMemory(0))
	p.stall = func(ctx context.Context, _ string, _ int) error { <-ctx.Done(); return ctx.Err() }
	ctx, cancel := context.WithTimeout(context.Background(), 20*time.Millisecond)
	defer cancel()
	if _, err := p.Similar(ctx, req); !errors.Is(err, context.DeadlineExceeded) { // the best sellers have no budget here
		t.Errorf("past the caller's deadline: %v", err)
	}
	p.Budgets.Retrieval = 2 * time.Millisecond
	if resp, err := p.Similar(context.Background(), req); err != nil || !slices.Equal(resp.Degraded, []string{PopularTimeout}) {
		t.Errorf("past its budget: %+v, %v; want the timeout", resp, err)
	}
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
