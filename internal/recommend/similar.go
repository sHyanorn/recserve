package recommend

import (
	"context"
	"errors"
	"fmt"

	"github.com/sHyanorn/recserve/internal/vec"
)

// SimilarRequest asks for the items that go with one item, as an item page
// shows them (D100).
type SimilarRequest struct {
	Item    string // raw item ID
	K       int
	TS      int64    // the best sellers are those before TS
	Exclude []string // raw item IDs never to return
}

// ErrUnknownItem is returned for an item the bundle does not know.
var ErrUnknownItem = errors.New("the bundle does not know the item")

// Similar returns the K items that go with the request's item, each with
// its source: first those of the item's row in the bundle's table for item
// pages, which holds only what several customers bought with it (D415), then
// the best sellers of its narrowest category that has one to add (D433) and
// behind them the whole shop's, as one list (D441). The one at position r of
// either scores 1 / (r + 1). A bundle without the table, as those built before
// it, answers with the best sellers alone. They are read only if the row leaves
// places empty, within the retrieval budget of Recommend, and what fails is
// reported as there.
func (p *Pipeline) Similar(ctx context.Context, req SimilarRequest) (Response, error) {
	if req.K <= 0 || req.K > MaxK {
		return Response{}, fmt.Errorf("k must be in 1..%d", MaxK)
	}
	b := p.Bundle
	if b.Stream != nil && p.Fresh == nil {
		return Response{}, fmt.Errorf("bundle %s reads the stream state, which the pipeline does not have", b.ModelVersion)
	}
	item, ok := b.Lookup(req.Item)
	if !ok {
		return Response{}, fmt.Errorf("%w: %q, version %s", ErrUnknownItem, req.Item, b.ModelVersion)
	}
	var d degradation
	out := p.outOfStock(&d)
	pick := picks{k: req.K, ids: b.IDs, out: map[int32]bool{}, taken: map[int32]bool{}, items: []Item{}}
	if !p.skipSeenFilter {
		pick.out = p.excluding(out, req.Exclude)
	}
	pick.out[item] = true
	pick.add(b.PageRow(item), SourceCooc)
	if !pick.full() {
		p.reportBehind(&d)
		rctx, cancel := within(ctx, p.Budgets.Retrieval)
		defer cancel()
		if err := p.stalled(rctx, stagePopular, -1); err != nil {
			if err := ended(ctx, stagePopular); err != nil {
				return Response{}, err
			}
			d.add(timeoutOr(err, PopularTimeout, PopularError), err)
		} else {
			p.reportEmpty(req.TS, &d)
			n, in := len(pick.out)+len(pick.taken)+pick.k, b.Narrowest(item, func(id int32) bool { return !pick.out[id] && !pick.taken[id] })
			best := p.bestSellers(req.TS, n, in)
			if in != nil {
				for _, h := range p.bestSellers(req.TS, n, nil) {
					best = append(best, vec.Hit{ID: h.ID, Score: 1 / float64(len(best)+1)})
				}
			}
			pick.add(best, SourcePopular)
		}
	}
	return Response{ModelVersion: b.ModelVersion, Items: pick.items, Degraded: d.list(), Failures: d.failures}, nil
}

// picks collects the items of an answer, each once, from hits given in
// order, up to k.
type picks struct {
	k     int
	ids   []string
	out   map[int32]bool // never to pick
	taken map[int32]bool
	items []Item
}

func (s *picks) full() bool { return len(s.items) == s.k }

func (s *picks) add(hits []vec.Hit, source string) {
	for _, h := range hits {
		if s.full() || s.out[h.ID] || s.taken[h.ID] {
			continue
		}
		s.taken[h.ID] = true
		s.items = append(s.items, Item{ID: s.ids[h.ID], Score: h.Score, Source: source})
	}
}
