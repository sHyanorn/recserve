package recommend

import (
	"context"
	"errors"
	"fmt"
	"maps"
	"math"
	"slices"
	"testing"

	"github.com/sHyanorn/recserve/internal/bundle"
	"github.com/sHyanorn/recserve/internal/dataset"
	"github.com/sHyanorn/recserve/internal/fresh"
	"github.com/sHyanorn/recserve/internal/history"
	"github.com/sHyanorn/recserve/internal/npy"
	"github.com/sHyanorn/recserve/internal/onnx/onnxtest"
	"github.com/sHyanorn/recserve/internal/stock"
)

const oneDay = 86_400_000

// partnered returns a pipeline over streamBundle with a table of partners, in
// which item 3 weighs 4 beside item 1, 2 beside item 2 and 64 beside item 6,
// item 4 weighs 8 beside item 1, items 1 and 2 weigh 32 beside each other and
// item 5 has none, and what its ranker reads of partner_sum for each candidate
// of the last request, as the sum of the weights.
func partnered(t *testing.T, h history.Store) (*Pipeline, map[string]float64) {
	t.Helper()
	b := streamBundle(t)
	b.RankerFeatures = append(slices.Clone(b.RankerFeatures), bundle.PartnerSum)
	b.Partners = make([]npy.Pair, 3*(b.ItemCount+1))
	for item, row := range map[int][]npy.Pair{1: {{ID: 2, Weight: 32}, {ID: 4, Weight: 8}, {ID: 3, Weight: 4}}, 2: {{ID: 1, Weight: 32}, {ID: 3, Weight: 2}}, 6: {{ID: 3, Weight: 64}}} {
		copy(b.Partners[3*item:], row)
	}
	p, sums := newPipeline(t, b, h), map[string]float64{}
	p.Fresh = fresh.New(b.ItemCount)
	p.rankWith = rankFunc(func(_ context.Context, x []float32) ([]float32, error) {
		clear(sums)
		out := make([]float32, 0, len(x)/12)
		for row := range slices.Chunk(x, 12) {
			item := math.Round(1 / float64(row[3])) // item_norm of mean.onnx's items is 1 / i
			sums[fmt.Sprint("item", item)] = math.Expm1(float64(row[11]))
			out = append(out, row[11])
		}
		return out, nil
	})
	return p, sums
}

func bought(user, item string, ts int64) history.Event {
	return history.Event{ID: history.EventID(user, item, ts), User: user, Item: item, TS: ts}
}

// What the ranker reads of partner_sum for item 3 and for item 4, whose weights
// are partnered's.
func TestPartnerSum(t *testing.T) {
	const ts = 1000 * oneDay
	longest := make([]history.Event, MaxRecent+1) // item 6 first, then 500 lines of item 5
	for i := range longest {
		longest[i] = bought("u", "item5", ts-int64(MaxRecent+1-i))
	}
	longest[0].Item = "item6"
	for name, tc := range map[string]struct {
		events       []history.Event
		req          Request
		third, forth float64
	}{
		"a line of now and one of 120 days ago": {[]history.Event{bought("u", "item1", ts-120*oneDay), bought("u", "item2", ts-1)}, Request{TS: ts}, 4./2 + 2, 8. / 2},
		"the same 120 days later":               {[]history.Event{bought("u", "item1", ts-120*oneDay), bought("u", "item2", ts-1)}, Request{TS: ts + 120*oneDay}, 4./4 + 2./2, 8. / 4},
		"a line at the request's time":          {[]history.Event{bought("u", "item1", ts-1), bought("u", "item2", ts)}, Request{TS: ts}, 4, 8},
		"a line from a clock that is ahead":     {[]history.Event{bought("u", "item1", ts+oneDay)}, Request{TS: ts, Now: true}, 4, 8},
		"an item bought twice":                  {[]history.Event{bought("u", "item1", ts-2), bought("u", "item1", ts-1)}, Request{TS: ts}, 8, 16},
		"an event that came twice":              {[]history.Event{bought("u", "item1", ts-1), bought("u", "item2", ts-1), bought("u", "item1", ts-1)}, Request{TS: ts}, 4 + 2, 8},
		"an item without partners":              {[]history.Event{bought("u", "item5", ts-1)}, Request{TS: ts}, 0, 0},
		"an item no longer in the bundle": {[]history.Event{bought("u", "item1", ts-240*oneDay), bought("u", "gone", ts-120*oneDay), bought("u", "item2", ts-1)},
			Request{TS: ts}, 4./4 + 2, 8. / 4},
		"501 lines, the oldest of item 6":           {longest, Request{TS: ts}, 0, 0},
		"500 lines":                                 {longest[:MaxRecent], Request{TS: ts}, 64, 0},
		"another customer's lines":                  {[]history.Event{bought("u", "item5", ts-1), bought("v", "item1", ts-1)}, Request{TS: ts}, 0, 0},
		"a history that cannot be read, but recent": {nil, Request{TS: ts, Recent: []string{"item1", "gone", "item2"}}, 4 + 2, 8},
	} {
		t.Run(name, func(t *testing.T) {
			var h history.Store = storeWith(t, tc.events...)
			if tc.events == nil {
				h = unread{}
			}
			p, sums := partnered(t, h)
			tc.req.User, tc.req.K = "u", 3
			if _, err := p.Recommend(context.Background(), tc.req); err != nil {
				t.Fatal(err)
			}
			if math.Abs(sums["item3"]-tc.third) > 1e-4 || math.Abs(sums["item4"]-tc.forth) > 1e-4 {
				t.Errorf("item 3 sums to %g and item 4 to %g, want %g and %g", sums["item3"], sums["item4"], tc.third, tc.forth)
			}
		})
	}
}

// unread is a store that cannot be read.
type unread struct{ history.Store }

func (unread) Before(context.Context, string, int64, int) ([]string, []int64, error) {
	return nil, nil, errors.New("store down")
}

// A line that comes while the gateway serves counts in the next answer, and
// once, though the files that the gateway read at its start had it too.
func TestPartnerSumOfALiveEvent(t *testing.T) {
	const ts = 1000 * oneDay
	h := storeWith(t, bought("u", "item1", ts-1))
	p, sums := partnered(t, h)
	for n, want := range []float64{4, 4, 4 + 2} {
		if n > 0 { // the line of before, then a new one
			if err := h.Append(context.Background(), []history.Event{bought("u", fmt.Sprint("item", n), ts-1)}); err != nil {
				t.Fatal(err)
			}
		}
		if _, err := p.Recommend(context.Background(), Request{User: "u", K: 3, TS: ts}); err != nil {
			t.Fatal(err)
		}
		if math.Abs(sums["item3"]-want) > 1e-4 {
			t.Errorf("after %d events item 3 sums to %g, want %g", n, sums["item3"], want)
		}
	}
}

// partner_sum names no candidate and brings none back: a customer without a
// history is not ranked, and the item that it lifts most is not shown when it
// is out of stock or excluded.
func TestPartnerSumLetsNoItemIn(t *testing.T) {
	const ts = 1000 * oneDay
	p, sums := partnered(t, storeWith(t, bought("u", "item1", ts-1)))
	sell := func(items ...int32) {
		for user := range uint32(Sellers) {
			for _, i := range items {
				p.Fresh.Add(fresh.Event{Item: i, User: user, TS: ts - 1})
			}
		}
	}
	sell(7)
	sums["not asked"] = 1
	resp, err := p.Recommend(context.Background(), Request{User: "nobody", K: 3, TS: ts})
	if err != nil || len(resp.Items) != 1 || resp.Items[0].ID != "item7" || resp.Ranking != RankedByRetrieval || sums["not asked"] != 1 {
		t.Errorf("without a history %+v, %v; the ranker read %v", resp, err, sums)
	}
	sell(2, 4) // so that the best sellers name them too, which no filter precedes
	first := func(req Request) string {
		t.Helper()
		req.User, req.K, req.TS = "u", 3, ts
		resp, err := p.Recommend(context.Background(), req)
		if err != nil || len(resp.Items) != 3 {
			t.Fatalf("%v, %v", resp, err)
		}
		return resp.Items[0].ID
	}
	if got := first(Request{}); got != "item2" {
		t.Errorf("first is %s, want item2, which weighs most", got)
	}
	if got := first(Request{Exclude: []string{"item2"}}); got != "item4" {
		t.Errorf("without item 2 the first is %s, want item4", got)
	}
	p.Stock = stock.New(nil)
	if _, _, err := p.Stock.Replace(context.Background(), []string{"item2", "item4"}); err != nil {
		t.Fatal(err)
	}
	if got := first(Request{}); got != "item3" {
		t.Errorf("with items 2 and 4 out of stock the first is %s, want item3", got)
	}
}

// own.npy does not weigh partner_sum: the customer's own items score as they
// would with no partner in the table, though items 1 and 2 weigh 32 beside each
// other, and the weight behind those of the eleven features is that of how often
// each was bought.
func TestOwnItemsDoNotReadPartnerSum(t *testing.T) {
	const ts = 1000 * oneDay
	p, _ := partnered(t, storeWith(t, bought("u", "item1", ts-120*oneDay), bought("u", "item1", ts-2), bought("u", "item2", ts-1)))
	p.Bundle.Own = []float32{1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 100, 0}
	own := func() map[string]float64 {
		t.Helper()
		resp, err := p.Recommend(context.Background(), Request{User: "u", K: 10, Own: 10, OwnAuto: true, TS: ts})
		if err != nil {
			t.Fatal(err)
		}
		got := map[string]float64{}
		for _, i := range resp.Items {
			if i.Own {
				got[i.ID] = i.Score
			}
		}
		return got
	}
	got := own()
	clear(p.Bundle.Partners)
	if want := own(); len(got) != 2 || !maps.Equal(got, want) || got["item1"] < 100*math.Log(3) || got["item2"] > 100*math.Log(3) {
		t.Errorf("own items %v, without a partner %v; want the same, item 1 with 100 ln 3 and more", got, want)
	}
}

// With a table of partners an answer depends on the times of the history, so
// its cache key holds them; without one it does not.
func TestPartnerCacheKey(t *testing.T) {
	p, _ := partnered(t, storeWith(t))
	req, hist := Request{User: "u", K: 5, TS: 9}, []int32{1, 2}
	key := func(times ...int64) any { return p.cacheKey(req, hist, times, none) }
	if key(3, 4) == key(3, 5) || key(3, 4) != key(3, 4) {
		t.Error("with the table, the key does not hold the times")
	}
	p.Bundle.Partners = nil
	if key(3, 4) != key(3, 5) {
		t.Error("without the table, the key holds the times")
	}
}

// The features of a request are those of build.py's golden case with a table of
// partners, from the same events (testdata.py's PARTNER_EVENTS).
func TestPartnerFeaturesMatchBuild(t *testing.T) {
	b := streamBundle(t)
	b.RankerFeatures = append(slices.Clone(b.RankerFeatures), bundle.PartnerSum)
	table, err := npy.Parse(onnxtest.Model(t, "partners.npy"))
	if err != nil {
		t.Fatal(err)
	}
	b.Partners = table.Pairs
	rows := []dataset.Row{{User: "a", Item: "item1", TS: 160 * oneDay}, {User: "a", Item: "item2", TS: 280 * oneDay},
		{User: "b", Item: "item2", TS: oneDay}, {User: "b", Item: "item3", TS: 2 * oneDay}, {User: "b", Item: "item2", TS: 3 * oneDay},
		{User: "c", Item: "item1", TS: oneDay}, {User: "c", Item: "item3", TS: 2 * oneDay}, {User: "c", Item: "item4", TS: 3 * oneDay}}
	store := storeWith(t, events(rows)...)
	s, err := streamState(b, store, rows)
	if err != nil {
		t.Fatal(err)
	}
	checkFeaturesMatchBuild(t, b, s, "partner_golden.jsonl", func(int, []int32) (history.Store, string) { return store, "a" })
}
