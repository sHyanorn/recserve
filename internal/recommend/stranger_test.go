package recommend

import (
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"math/rand/v2"
	"slices"
	"testing"

	"github.com/sHyanorn/recserve/internal/bundle"
	"github.com/sHyanorn/recserve/internal/bundle/bundletest"
	"github.com/sHyanorn/recserve/internal/experiment"
	"github.com/sHyanorn/recserve/internal/fresh"
	"github.com/sHyanorn/recserve/internal/history"
)

// strangerCases calls visit with random pipelines over a ranker, half of
// them with a stream state over a window of 20, and the events of it.
func strangerCases(t *testing.T, visit func(p *Pipeline, r *rand.Rand, sold []fresh.Event)) {
	t.Helper()
	r := rand.New(rand.NewPCG(101, 0))
	sellers := rand.New(rand.NewPCG(102, 0)) // of its own, so that r draws what it drew before events had users
	for c := range 60 {
		p, err := randomPipeline(r, 5+r.IntN(40), 5)
		if err != nil {
			t.Fatal(err)
		}
		p.rankWith = linearRanker
		var sold []fresh.Event
		if c%2 == 0 {
			for range 100 {
				sold = append(sold, fresh.Event{Item: int32(1 + r.IntN(p.Bundle.ItemCount)), User: uint32(sellers.IntN(5)), TS: int64(r.IntN(100)), Prev: []int32{int32(1 + r.IntN(p.Bundle.ItemCount))}})
			}
			p.Fresh, p.FreshWindow = fresh.New(p.Bundle.ItemCount), 20
			p.Fresh.Add(sold...)
		}
		visit(p, r, sold)
	}
}

// The answers to users with a history, one event or many, are byte for byte
// those recorded, but for places left empty, which the next best sellers fill
// (D105). The digest was 46c66dab… from commit 8e3ec63, before a user without a
// history got the best sellers in plain order, until the rerank for diversity
// was taken out (D140): that code with a weight of 0 for diversity gives this one.
func TestKnownUsersAnswerAsBefore(t *testing.T) {
	h := sha256.New()
	var few, answers, filled int
	strangerCases(t, func(p *Pipeline, r *rand.Rand, _ []fresh.Event) {
		ctx := context.Background()
		for u := range 5 {
			for range 6 {
				user, ts := fmt.Sprint("u", u), int64(20+r.IntN(90))
				if r.IntN(2) == 0 { // a user of one or two events
					user = fmt.Sprint("few", u)
					if err := p.History.Append(ctx, []history.Event{{ID: 1, User: user, Item: fmt.Sprint("i", 1+u), TS: 5}, {ID: 2, User: user, Item: fmt.Sprint("i", 2+u), TS: 50}}); err != nil {
						t.Fatal(err)
					}
				}
				hist, _, err := p.History.Before(ctx, user, ts, 0)
				if err != nil {
					t.Fatal(err)
				}
				known := len(internalIDs(p.Bundle, hist))
				if known == 0 {
					continue
				}
				if known <= 2 {
					few++
				}
				req := Request{User: user, K: 1 + r.IntN(20), Own: 0, TS: ts, Exclude: []string{"i3"}}
				p.noNextBest = true
				resp, err := p.Recommend(ctx, req)
				if err != nil {
					t.Fatal(err)
				}
				p.noNextBest = false
				if full, err := p.Recommend(ctx, req); err != nil || !slices.Equal(full.Items[:min(len(resp.Items), len(full.Items))], resp.Items) {
					t.Fatalf("%+v: %v, %v; want the items of before first, %v", req, full.Items, err, resp.Items)
				} else if len(full.Items) > len(resp.Items) {
					filled++
				}
				body, err := json.Marshal(resp)
				if err != nil {
					t.Fatal(err)
				}
				h.Write(append(body, '\n'))
				answers++
			}
		}
	})
	const recorded = "683a9ddce128dd625a5e509e220a53e5cacf2b274db3aac86bcef13bfcb1e480"
	if got := hex.EncodeToString(h.Sum(nil)); got != recorded || few < 100 || filled == 0 {
		t.Errorf("%d answers, %d of them to users with one or two events, %d with places left filled: SHA-256 %s, want %s", answers, few, filled, got, recorded)
	}
}

// A user without a history gets the best sellers in plain order, as a plain
// count of the customers with an event in the window gives them, and then the bundle's list, or that
// alone without a stream state or an event in the window: the ranker runs in no
// arm, and the answer says so. The same holds for one whose items the bundle
// does not know. Where the bundle names a shorter window for new customers, the
// best sellers in that one stand before those of the window (D285).
func TestStrangerGetsTheBestSellers(t *testing.T) {
	strangerCases(t, func(p *Pipeline, r *rand.Rand, sold []fresh.Event) {
		p.rankWith = rankFunc(func(context.Context, []float32) ([]float32, error) {
			t.Error("the ranker ran")
			return nil, errors.New("no ranker for a stranger")
		})
		ctx := context.Background()
		b := p.Bundle
		if err := p.History.Append(ctx, []history.Event{{ID: 1, User: "elsewhere", Item: "unknown", TS: 5}}); err != nil {
			t.Fatal(err)
		}
		for i := range 10 {
			ts := int64(1 + r.IntN(110))
			best := ranked(customers(sold, len(b.IDs), ts-20, ts))
			empty := p.Fresh != nil && len(best) == 0
			if b.Stream = nil; p.Fresh != nil && i%2 == 1 {
				b.Stream = &bundle.Stream{PopularWindowMS: 20, NewCustomerWindowMS: 7}
				best = slices.Concat(ranked(customers(sold, len(b.IDs), ts-7, ts)), best)
			}
			best = append(best, b.Popular...)
			exclude := []string{b.IDs[1+r.IntN(b.ItemCount)], "nothing"}
			for _, id := range best[:r.IntN(len(best)+1)] { // the first of them, all at times
				exclude = append(exclude, b.IDs[id])
			}
			k := 1 + r.IntN(20)
			want := []Item{}
			for rank, id := range best {
				if len(want) < k && !slices.Contains(exclude, b.IDs[id]) && !slices.ContainsFunc(want, func(it Item) bool { return it.ID == b.IDs[id] }) {
					want = append(want, Item{ID: b.IDs[id], Score: 1 / float64(rank+1)})
				}
			}
			req := Request{User: []string{"nobody", "elsewhere"}[i%2], K: k, Own: r.IntN(k + 1), TS: ts, Exclude: exclude, Arm: experiment.Arm{Name: "a", Mode: []experiment.Mode{experiment.Ranker, experiment.Retrieval}[i/5]}}
			resp, err := p.Recommend(ctx, req)
			if err != nil {
				t.Fatal(err)
			}
			if !slices.Equal(resp.Items, want) || resp.Ranking != RankedByRetrieval || resp.Coverage != nil || slices.Contains(resp.Degraded, StreamWindowEmpty) != empty {
				t.Fatalf("%+v: %+v, want %v by retrieval, the window empty %v", req, resp, want, empty)
			}
		}
	})
}

// ranked returns the IDs with a count in n above 0, the highest first.
func ranked(n []int) (best []int32) {
	for most := slices.Max(n); most > 0; most-- {
		for id, k := range n {
			if k == most {
				best = append(best, int32(id))
			}
		}
	}
	return best
}

// The window for new customers is theirs alone: a customer with an event the
// bundle knows, and an item page, read as without it. A cache keeps the answers
// of both apart, since the bundle's version does not name the window.
func TestNewCustomersWindowIsTheirsAlone(t *testing.T) {
	both := 0
	strangerCases(t, func(p *Pipeline, r *rand.Rand, sold []fresh.Event) {
		if p.Fresh == nil {
			return
		}
		p.Cache = memoryCache()
		ask := func(user string, ts int64) (out [2][]Item) {
			t.Helper()
			for i, w := range []int64{0, 7} {
				p.Bundle.Stream = &bundle.Stream{PopularWindowMS: 20, NewCustomerWindowMS: w}
				resp, err := p.Recommend(context.Background(), Request{User: user, K: 5, TS: ts})
				if err != nil {
					t.Fatal(err)
				}
				out[i] = resp.Items
				page, err := p.Similar(context.Background(), SimilarRequest{Item: "i1", K: 5, TS: ts})
				if err != nil {
					t.Fatal(err)
				}
				if user != "nobody" {
					out[i] = append(out[i], page.Items...)
				}
			}
			return out
		}
		for u := range 5 {
			ts := int64(50 + r.IntN(50))
			if err := p.History.Append(context.Background(), []history.Event{{ID: 1, User: fmt.Sprint("u", u), Item: "i2", TS: 1}}); err != nil {
				t.Fatal(err)
			}
			if got := ask(fmt.Sprint("u", u), ts); !slices.Equal(got[0], got[1]) {
				t.Fatalf("a customer with a history gets %v and %v", got[0], got[1])
			}
			if got := ask("nobody", ts); !slices.Equal(got[0], got[1]) {
				both++
			}
		}
	})
	if both < 50 {
		t.Errorf("%d answers to new customers changed with their window", both)
	}
}

// With the best sellers out of stock, an answer is filled with the next best
// ones, however many are named in exclude: a stranger's, one to a user whose
// only item has neither partners nor a vector, and an item page of such an
// item. The next of the window come first, then the bundle's list (D105).
func TestNextBestSellersFillAnAnswer(t *testing.T) {
	const items, inWindow = 300, 200
	ids, popular := []string{""}, []int32{}
	for i := 1; i <= items; i++ {
		ids, popular = append(ids, fmt.Sprint("i", i)), append(popular, int32(i))
	}
	b := bundle.New(bundle.Manifest{ModelVersion: "t", ItemCount: items, Dim: 2, MaxSeqLen: 5}, ids, matrix(t, 2, make([]float32, 2*(items+1))), make([]int32, (items+1)*bundle.CoocWidth), bundletest.Counts(make([]int32, (items+1)*bundle.CoocWidth)), popular)
	last := ids[items]
	p := newPipeline(t, b, storeWith(t, history.Event{ID: 1, User: "u", Item: last, TS: 5}))
	p.Fresh, p.FreshWindow = fresh.New(items), 1000
	for i := 1; i <= inWindow; i++ { // most customers bought item inWindow, one item 1
		for user := range i {
			p.Fresh.Add(fresh.Event{Item: int32(i), User: uint32(user), TS: 50})
		}
	}
	for ts := range int64(30) { // of one customer on item 50, which move it nowhere (D107)
		p.Fresh.Add(fresh.Event{Item: 50, TS: ts})
	}
	var best []string // of the window, then the rest of the bundle's list
	for i := inWindow; i > 0; i-- {
		best = append(best, ids[i])
	}
	best = append(best, ids[inWindow+1:items]...) // but for last, which u has
	for _, c := range []struct{ excluded, k, want int }{{0, 10, 10}, {100, 10, 10}, {95, 10, 10}, {60, 50, 50}, {130, 30, 30}, {195, 10, 10}, {250, 100, 49}, {299, 10, 0}} {
		want := best[c.excluded : c.excluded+c.want]
		for _, user := range []string{"stranger", "u"} {
			resp, err := p.Recommend(context.Background(), Request{User: user, K: c.k, TS: 100, Exclude: append([]string{last}, best[:c.excluded]...)})
			if err != nil {
				t.Fatal(err)
			}
			var got []string
			for i, it := range resp.Items {
				got = append(got, it.ID)
				if i > 0 && it.Score > resp.Items[i-1].Score {
					t.Errorf("%s, %d of %d excluded: %v scores more than the item before it, %v", user, c.excluded, c.k, it, resp.Items[i-1])
				}
			}
			if !slices.Equal(got, want) || len(resp.Degraded) > 0 {
				t.Errorf("%s, k %d with the %d best excluded: %v, degraded %v; want %v", user, c.k, c.excluded, got, resp.Degraded, want)
			}
		}
		resp, err := p.Similar(context.Background(), SimilarRequest{Item: last, K: c.k, TS: 100, Exclude: best[:c.excluded]})
		if err != nil {
			t.Fatal(err)
		}
		var got []string
		for _, it := range resp.Items {
			got = append(got, it.ID)
		}
		if !slices.Equal(got, want) || c.want > 0 && resp.Items[0].Source != SourcePopular {
			t.Errorf("similar, k %d with the %d best excluded: %v, want %v from %s", c.k, c.excluded, resp.Items, want, SourcePopular)
		}
	}
}

// 700 events of one customer on one item put it behind the items that two and
// three customers bought once, for a stranger and where best sellers fill an
// item page. The candidates of a user with a history count events, as the
// ranker was trained on them (D107).
func TestOneCustomerDoesNotMakeTheBestSellers(t *testing.T) {
	b := bundle.New(bundle.Manifest{ModelVersion: "t", ItemCount: 4, Dim: 2, MaxSeqLen: 5}, []string{"", "loud", "two", "three", "had"},
		matrix(t, 2, make([]float32, 10)), make([]int32, 5*bundle.CoocWidth), bundletest.Counts(make([]int32, 5*bundle.CoocWidth)), []int32{4})
	p := newPipeline(t, b, storeWith(t, history.Event{ID: 1, User: "u", Item: "had", TS: 5}))
	feed := fresh.NewFeed(0)
	for i := range 700 {
		feed.Add(history.Event{ID: uint64(i), User: "one", Item: "loud", TS: int64(100 + i)})
	}
	for i, item := range []string{"two", "two", "three", "three", "three"} {
		feed.Add(history.Event{ID: uint64(1000 + i), User: fmt.Sprint("c", i), Item: item, TS: int64(100 + i)})
	}
	state, release := feed.State("t", b.ItemCount, b.Lookup)
	defer release()
	p.Fresh, p.FreshWindow = state, 10_000
	want := func(what string, items []Item, order ...string) {
		t.Helper()
		var got []string
		for _, it := range items {
			got = append(got, it.ID)
		}
		if !slices.Equal(got, order) {
			t.Errorf("%s: %v, want %v", what, got, order)
		}
	}
	ctx := context.Background()
	for user, order := range map[string][]string{"stranger": {"three", "two", "loud"}, "u": {"loud", "three", "two"}} {
		resp, err := p.Recommend(ctx, Request{User: user, K: 3, TS: 1000})
		if err != nil {
			t.Fatal(err)
		}
		want(user, resp.Items, order...)
	}
	resp, err := p.Similar(ctx, SimilarRequest{Item: "had", K: 3, TS: 1000})
	if err != nil {
		t.Fatal(err)
	}
	want("the item page", resp.Items, "three", "two", "loud")
}
