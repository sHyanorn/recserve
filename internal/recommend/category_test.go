package recommend

import (
	"cmp"
	"context"
	"errors"
	"fmt"
	"math/rand/v2"
	"slices"
	"testing"

	"github.com/sHyanorn/recserve/internal/bundle"
	"github.com/sHyanorn/recserve/internal/experiment"
	"github.com/sHyanorn/recserve/internal/fresh"
	"github.com/sHyanorn/recserve/internal/stock"
)

// someCategories gives b categories: two drawn from the whole shop, so that an
// item is in several, one within the first, one of every item and one of none.
func someCategories(r *rand.Rand, b *bundle.Bundle) {
	b.Categories = map[string]*bundle.Category{}
	add := func(name string, in *bundle.Category, share float64) {
		var ids []int32
		for id := int32(1); int(id) <= b.ItemCount; id++ {
			if in.Has(id) && r.Float64() < share {
				ids = append(ids, id)
			}
		}
		best := slices.Clone(ids)
		r.Shuffle(len(best), func(i, j int) { best[i], best[j] = best[j], best[i] })
		b.Categories[name] = &bundle.Category{Best: best, IDs: ids}
	}
	add("A", nil, .6)
	add("A > B", b.Categories["A"], .4)
	add("C", nil, .3)
	add("all", nil, 1)
	add("none", nil, 0)
}

var categoryNames = []string{"A", "A > B", "C", "all", "none"}

// names returns the raw IDs of items.
func names(items []Item) (out []string) {
	for _, it := range items {
		out = append(out, it.ID)
	}
	return out
}

// An answer with a category holds items of it alone. In a shop that one answer
// can hold, it is what the whole shop's answer has of the category, in the same
// order and with the same scores, and then the rest of the category. So the
// items out of stock, the excluded and the seen ones are not in it, and own
// items, by number and by "auto", are those of the category. The answers to one
// request for several categories do not meet in the cache.
func TestCategoryIsTheWholeShopsAnswerFiltered(t *testing.T) {
	ctx := context.Background()
	var asked, ranked, owned, added int
	strangerCases(t, func(p *Pipeline, r *rand.Rand, sold []fresh.Event) {
		b := p.Bundle
		if slices.Contains(b.InvNorms[1:], 0) { // which the shards leave out and a category does not
			return
		}
		for _, e := range sold { // else those of few customers come after the whole of a category, and before the rest of the shop
			b.Popular = append(b.Popular, e.Item)
		}
		someCategories(r, b)
		ownRow(p, r.Float32(), 6*r.Float32())
		p.Stock = stock.New(nil)
		setStock(t, p.Stock, b.IDs[1+r.IntN(b.ItemCount)], b.IDs[1+r.IntN(b.ItemCount)])
		whole := *p
		p.Cache = memoryCache()
		for range 12 {
			req := Request{User: []string{"u0", "u1", "u2", "nobody"}[r.IntN(4)], K: MaxK, TS: int64(1 + r.IntN(110)), Exclude: []string{b.IDs[1+r.IntN(b.ItemCount)], "nothing"}}
			all, err := whole.Recommend(ctx, req)
			if err != nil {
				t.Fatal(err)
			}
			req.Own, req.OwnAuto = MaxK, true
			auto, err := whole.Recommend(ctx, req)
			if err != nil {
				t.Fatal(err)
			}
			hist, _, err := p.History.Before(ctx, req.User, req.TS, 0)
			if err != nil {
				t.Fatal(err)
			}
			out, _ := p.Stock.List()
			gone := slices.Concat(req.Exclude, out.Items)
			k, own := 1+r.IntN(12), r.IntN(6)
			for _, name := range categoryNames {
				in := b.Categories[name]
				outside := func(raw string) bool { id, ok := b.Lookup(raw); return !ok || !in.Has(id) }
				ask := func(k, own int, auto bool) Response {
					req := req
					req.Category, req.K, req.Own, req.OwnAuto = name, k, min(own, k), auto
					resp, err := p.Recommend(ctx, req)
					if err != nil {
						t.Fatal(err)
					}
					for i, it := range resp.Items {
						if outside(it.ID) || slices.Contains(gone, it.ID) || slices.Contains(hist, it.ID) != it.Own || slices.Contains(names(resp.Items[:i]), it.ID) {
							t.Fatalf("%+v: %+v of %v, which is out of stock, excluded, seen, there twice or in another category", req, it, resp.Items)
						}
					}
					asked++
					return resp
				}
				full := ask(MaxK, 0, false)
				want := slices.DeleteFunc(slices.Clone(all.Items), func(it Item) bool { return outside(it.ID) })
				n := min(len(want), len(full.Items))
				if got := full.Items[:n]; !slices.Equal(names(got), names(want)) || all.Coverage != nil && !slices.Equal(got, want) {
					t.Fatalf("%q for %+v: %v, want first %v", name, req, full.Items, want)
				}
				added += len(full.Items) - n
				left := 0
				for _, id := range in.IDs {
					if raw := b.IDs[id]; !slices.Contains(gone, raw) && !slices.Contains(hist, raw) {
						left++
					}
				}
				if len(full.Items) != left {
					t.Fatalf("%q for %+v: %d items, want all %d", name, req, len(full.Items), left)
				}

				some := ask(k, own, false)
				mine := naiveOwn(b, slices.DeleteFunc(slices.Clone(hist), outside), gone, min(own, k))
				want = slices.Concat(mine, full.Items[:min(k-len(mine), len(full.Items))])
				if !slices.Equal(some.Items, want) {
					t.Fatalf("%q, own %d of %d for %+v: %v, want %v", name, own, k, req, some.Items, want)
				}
				owned += len(mine)
				if full.Ranking != RankedByRanker || all.Coverage == nil {
					continue
				}
				ranked++
				best := slices.DeleteFunc(slices.Clone(auto.Items), func(it Item) bool { return outside(it.ID) })
				slices.SortStableFunc(best, func(a, b Item) int { // of equals the one that is not own first
					if a.Own != b.Own && a.Score == b.Score {
						return map[bool]int{true: 1, false: -1}[a.Own]
					}
					return cmp.Compare(b.Score, a.Score)
				})
				best = best[:min(k, len(best))]
				slices.SortStableFunc(best, func(a, b Item) int {
					return map[bool]int{true: 0, false: 1}[a.Own] - map[bool]int{true: 0, false: 1}[b.Own]
				})
				if got := ask(k, k, true); !slices.Equal(got.Items, best) {
					t.Fatalf("%q, own auto of %d for %+v: %v, want %v", name, k, req, got.Items, best)
				}
			}
		}
	})
	if asked < 5000 || ranked < 500 || owned < 500 || added < 100 {
		t.Errorf("%d answers, %d by the ranker, %d own items, %d items beyond the whole shop's: the cases say little", asked, ranked, owned, added)
	}
}

// Of a large category an answer in retrieval order holds the items whose vectors
// score highest among all of it, as many as asked for, and one by the ranker
// items of the category as well.
func TestLargeCategory(t *testing.T) {
	ctx := context.Background()
	r := rand.New(rand.NewPCG(306, 0))
	for range 10 {
		p, err := randomPipeline(r, 600+r.IntN(5000), 5)
		if err != nil {
			t.Fatal(err)
		}
		b := p.Bundle
		someCategories(r, b)
		p.rankWith = linearRanker
		for u := range 5 {
			hist, _, err := p.History.Before(ctx, fmt.Sprint("u", u), 100, 0)
			if err != nil {
				t.Fatal(err)
			}
			known := internalIDs(b, hist)
			uv, err := b.UserVector(ctx, known)
			if err != nil {
				t.Fatal(err)
			}
			if uv == nil {
				continue
			}
			for _, name := range []string{"A", "A > B", "C"} {
				in := b.Categories[name]
				var want []Item
				for _, h := range b.Vectors.TopK(uv, 50, func(id int32) bool { return id == 0 || !in.Has(id) || slices.Contains(known, id) }) {
					want = append(want, Item{ID: b.IDs[h.ID], Score: h.Score})
				}
				req := Request{User: fmt.Sprint("u", u), K: 50, TS: 100, Category: name, Arm: experiment.Arm{Mode: experiment.Retrieval}}
				resp, err := p.Recommend(ctx, req)
				if err != nil {
					t.Fatal(err)
				}
				if !slices.Equal(resp.Items, want) || *resp.Coverage != (Coverage{1, 1}) {
					t.Fatalf("%+v, %d items: %+v, want %v", req, len(in.IDs), resp, want)
				}
				req.Arm = experiment.Arm{}
				if resp, err = p.Recommend(ctx, req); err != nil {
					t.Fatal(err)
				}
				if len(resp.Items) != 50 || resp.Ranking != RankedByRanker || slices.ContainsFunc(resp.Items, func(it Item) bool { id, _ := b.Lookup(it.ID); return !in.Has(id) }) {
					t.Fatalf("%+v: %+v, want 50 of the category by the ranker", req, resp)
				}
			}
		}
	}
}

// A user without a history gets the best sellers of the category: those of the
// stream's window at the request's time by a plain count of the customers, then
// those of the bundle's list, then all others in the category's own order.
func TestStrangerGetsTheBestSellersOfTheCategory(t *testing.T) {
	byWindow := 0
	strangerCases(t, func(p *Pipeline, r *rand.Rand, sold []fresh.Event) {
		b := p.Bundle
		someCategories(r, b)
		for range 10 {
			ts := int64(1 + r.IntN(110))
			n := customers(sold, len(b.IDs), ts-20, ts)
			for _, name := range categoryNames {
				in := b.Categories[name]
				var want []string
				for _, id := range naiveSellers(n, b.Popular, in.Best) {
					if raw := b.IDs[id]; in.Has(id) && !slices.Contains(want, raw) {
						want = append(want, raw)
					}
				}
				if slices.Max(n) >= Sellers && len(want) > 0 {
					byWindow++
				}
				k := 1 + r.IntN(50)
				resp, err := p.Recommend(context.Background(), Request{User: "nobody", K: k, TS: ts, Category: name})
				if err != nil {
					t.Fatal(err)
				}
				if got := names(resp.Items); !slices.Equal(got, want[:min(k, len(want))]) || resp.Coverage != nil || !slices.IsSortedFunc(resp.Items, func(a, b Item) int { return cmp.Compare(b.Score, a.Score) }) {
					t.Fatalf("%q at %d: %+v, want the first %d of %v", name, ts, resp, k, want)
				}
			}
		}
	})
	if byWindow < 500 {
		t.Errorf("%d answers with best sellers in the window: the cases say little", byWindow)
	}
}

// A category whose items cannot be searched by their vectors is answered from
// the other sources, still with its own items alone, and the answer says so.
func TestCategoryDegrades(t *testing.T) {
	r := rand.New(rand.NewPCG(306, 1))
	p, err := randomPipeline(r, 400, 5)
	if err != nil {
		t.Fatal(err)
	}
	someCategories(r, p.Bundle)
	p.stall = func(_ context.Context, stage string, _ int) error {
		if stage == stageVector {
			return errors.New("no vectors")
		}
		return nil
	}
	resp, err := p.Recommend(context.Background(), Request{User: "u1", K: 20, TS: 100, Category: "C"})
	if err != nil {
		t.Fatal(err)
	}
	if len(resp.Items) != 20 || !slices.Equal(resp.Degraded, []string{VectorError}) || *resp.Coverage != (Coverage{1, 0}) {
		t.Errorf("%+v, want 20 items, %s and none of one part", resp, VectorError)
	}
	for _, it := range resp.Items {
		if id, _ := p.Bundle.Lookup(it.ID); !p.Bundle.Categories["C"].Has(id) {
			t.Errorf("%s is in another category", it.ID)
		}
	}
}
