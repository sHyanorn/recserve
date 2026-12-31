package recommend

import (
	"context"
	"math/rand/v2"
	"reflect"
	"slices"
	"testing"

	"github.com/sHyanorn/recserve/internal/fresh"
	"github.com/sHyanorn/recserve/internal/history"
	"github.com/sHyanorn/recserve/internal/stock"
	"github.com/sHyanorn/recserve/internal/valkeyclient"
)

// none is the list of a pipeline without a Stock.
var none = &unsold{list: &stock.List{}}

// setStock makes items the list of s.
func setStock(t *testing.T, s *stock.Stock, items ...string) {
	t.Helper()
	if _, _, err := s.Replace(context.Background(), items); err != nil {
		t.Fatal(err)
	}
}

// An answer with a list of items out of stock is the one in which the request
// names them in Exclude beside its own: the same items, scores and places
// filled, for a user with a history, own items, a stranger and an item page.
func TestStockIsAsExcluded(t *testing.T) {
	ctx := context.Background()
	var answers, changed int
	strangerCases(t, func(p *Pipeline, r *rand.Rand, _ []fresh.Event) {
		bare := *p
		p.Stock = stock.New(nil)
		some := func(n int) (raws []string) {
			for range r.IntN(n + 1) {
				raws = append(raws, p.Bundle.IDs[1+r.IntN(p.Bundle.ItemCount)])
			}
			return append(raws, "nothing")
		}
		for range 10 {
			out, exclude := some(p.Bundle.ItemCount), some(3)
			setStock(t, p.Stock, out...)
			k := 1 + r.IntN(20)
			req := Request{User: []string{"u0", "u1", "nobody"}[r.IntN(3)], K: k, Own: r.IntN(k + 1), TS: int64(1 + r.IntN(110)), Exclude: exclude}
			page := SimilarRequest{Item: p.Bundle.IDs[1+r.IntN(p.Bundle.ItemCount)], K: k, TS: req.TS, Exclude: exclude}
			ask := func(p *Pipeline, more []string) [2]Response {
				req, page := req, page
				req.Exclude, page.Exclude = slices.Concat(exclude, more), slices.Concat(exclude, more)
				a, err := p.Recommend(ctx, req)
				if err != nil {
					t.Fatal(err)
				}
				b, err := p.Similar(ctx, page)
				if err != nil {
					t.Fatal(err)
				}
				return [2]Response{a, b}
			}
			got, want, without := ask(p, nil), ask(&bare, out), ask(&bare, nil)
			if !reflect.DeepEqual(got, want) {
				t.Fatalf("out of stock %q, %+v: %+v, with them in exclude %+v", out, req, got, want)
			}
			answers++
			if !reflect.DeepEqual(got, without) {
				changed++
			}
		}
	})
	if changed < answers/2 {
		t.Errorf("the list changed %d of %d answers, want half or more", changed, answers)
	}
}

// An answer in the cache is found only under the list it was made with, by
// every gateway that holds that list, and one made without a list under none.
// An item page is never from the cache, which gateways of before 0.6.0 may
// share (D415).
func TestStockAndTheCache(t *testing.T) {
	ask := func(t *testing.T, p *Pipeline) (string, bool) {
		t.Helper()
		resp, err := p.Recommend(context.Background(), Request{User: "nobody", K: 2, TS: 5})
		if err != nil {
			t.Fatal(err)
		}
		page, err := p.Similar(context.Background(), SimilarRequest{Item: "f", K: 2, TS: 5})
		if err != nil {
			t.Fatal(err)
		}
		if page.Cached != nil {
			t.Fatal("an item page asked the cache")
		}
		for _, it := range slices.Concat(resp.Items, page.Items) {
			if list, _ := p.Stock.List(); slices.Contains(list.Items, it.ID) {
				return it.ID, *resp.Cached
			}
		}
		return "", *resp.Cached
	}
	run := func(t *testing.T, broken bool) (shown string) {
		p := newPipeline(t, similarBundle(t), history.NewMemory(0))
		p.Cache, p.Stock, p.keyWithoutStock = memoryCache(), stock.New(nil), broken
		q := newPipeline(t, similarBundle(t), p.History) // another gateway
		q.Cache, q.Stock, q.keyWithoutStock = p.Cache, stock.New(nil), broken
		for _, c := range []struct {
			p   *Pipeline
			out []string
			hit bool
		}{
			{p, nil, false},
			{p, nil, true},
			{p, []string{"e"}, false},
			{p, []string{"e"}, true}, // changed again, to the same items
			{q, nil, true},
			{q, []string{"e"}, true},
			{q, []string{"b", "c"}, false},
			{q, nil, true},
		} {
			setStock(t, c.p.Stock, c.out...)
			id, hit := ask(t, c.p)
			if broken {
				shown += id
				continue
			}
			if id != "" || hit != c.hit {
				t.Errorf("out of stock %q: cached %v, want %v; shown all the same %q", c.out, hit, c.hit, id)
			}
		}
		return shown
	}
	run(t, false)
	if run(t, true) == "" {
		t.Error("a key without the list showed no item out of stock")
	}
}

// While the list may have changed unseen, every answer says so, from whatever
// it is made, and none is taken from the cache.
func TestStockUnavailable(t *testing.T) {
	c, err := valkeyclient.Open("127.0.0.1:1")
	if err != nil {
		t.Fatal(err)
	}
	t.Cleanup(c.Close)
	p := newPipeline(t, similarBundle(t), history.NewMemory(0))
	p.Cache = memoryCache()
	for range 2 { // into the cache, and with a list never read
		resp, err := p.Recommend(context.Background(), Request{User: "nobody", K: 2, TS: 5})
		if err != nil {
			t.Fatal(err)
		}
		full, err := p.Similar(context.Background(), SimilarRequest{Item: "a", K: 1, TS: 5})
		if err != nil {
			t.Fatal(err)
		}
		page, err := p.Similar(context.Background(), SimilarRequest{Item: "f", K: 2, TS: 5})
		if err != nil {
			t.Fatal(err)
		}
		want := []string{}
		if p.Stock != nil {
			want = []string{StockUnavailable}
		}
		for i, r := range []Response{resp, full, page} {
			if !slices.Equal(r.Degraded, want) || len(r.Items) == 0 || p.Stock != nil && r.Cached != nil {
				t.Errorf("answer %d with a list %v: %+v, want degraded %q", i, p.Stock != nil, r, want)
			}
		}
		p.Stock = stock.New(c)
	}
}
