package recommend

import (
	"context"
	"crypto/sha256"
	"encoding/binary"
	"errors"
	"fmt"
	"math"
	"slices"

	"github.com/sHyanorn/recserve/internal/cache"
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
// its source: first those of the item's row in the bundle's co-occurrence
// table, in the row's order, scored 1 / (r + 1) at position r; then, of the
// VectorTop items with the highest inner product with the item's vector,
// those with the highest cosine, which is their score; then the best
// sellers, scored as the table's are. A source is read only if the ones
// before it leave places empty. The stages have the budgets of Recommend,
// and one that fails is skipped and reported as there.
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
	for r, h := range b.CoocRow(item) {
		pick.add(vec.Hit{ID: h.ID, Score: 1 / float64(r+1)}, SourceCooc)
	}
	if pick.full() || p.Cache == nil || len(d.reasons) > 0 {
		return p.fill(ctx, req, item, pick, &d)
	}
	rctx, cancel := within(ctx, p.Budgets.History)
	defer cancel()
	return p.cached(ctx, rctx, cancel, p.similarKey(req, out), func() (Response, error) { return p.fill(ctx, req, item, pick, &d) })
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

func (s *picks) add(h vec.Hit, source string) {
	if s.full() || s.out[h.ID] || s.taken[h.ID] {
		return
	}
	s.taken[h.ID] = true
	s.items = append(s.items, Item{ID: s.ids[h.ID], Score: h.Score, Source: source})
}

// fill gives the places that pick has left to the items nearest to item,
// then to the best sellers.
func (p *Pipeline) fill(ctx context.Context, req SimilarRequest, item int32, pick picks, d *degradation) (Response, error) {
	b := p.Bundle
	resp := Response{ModelVersion: b.ModelVersion}
	rctx, cancel := within(ctx, p.Budgets.Retrieval)
	defer cancel()
	if !pick.full() && b.InvNorms[item] != 0 {
		sctx, span := tracer.Start(rctx, "retrieval") // the shard searches' calls are its children
		hits, errs := p.searchShards(sctx, b.Vectors.Row(item), pick.out)
		span.End()
		if err := ended(ctx, "retrieval"); err != nil {
			return Response{}, err
		}
		var near []vec.Hit
		near, resp.Coverage = gathered(hits, errs, d)
		for _, h := range p.byCosine(item, near) {
			pick.add(h, SourceVector)
		}
	}
	if !pick.full() {
		p.reportBehind(d)
		best, err := p.popular(rctx, req.TS, true, false)
		if err != nil {
			if err := ended(ctx, stagePopular); err != nil {
				return Response{}, err
			}
			d.add(timeoutOr(err, PopularTimeout, PopularError), err)
		} else if p.Fresh != nil && len(best) == 0 {
			best = b.PopularHits()
			d.add(StreamWindowEmpty, nil)
		}
		for _, h := range best {
			pick.add(h, SourcePopular)
		}
		if err == nil && !pick.full() && !p.noNextBest {
			for _, h := range p.nextBest(req.TS, len(pick.out)+len(pick.taken)+pick.k, false) {
				pick.add(h, SourcePopular)
			}
		}
		resp.timed = p.Fresh != nil
	}
	resp.Items, resp.Degraded, resp.Failures = pick.items, d.list(), d.failures
	return resp, nil
}

// byCosine returns hits, whose scores are inner products with item's
// vector, scored and ordered by their cosine to it, ties to the lower ID.
func (p *Pipeline) byCosine(item int32, hits []vec.Hit) []vec.Hit {
	norm := func(id int32) float64 {
		row := p.Bundle.Vectors.Row(id)
		return math.Sqrt(vec.Dot(row, row))
	}
	out := slices.Clone(hits)
	for i, h := range out {
		out[i].Score = h.Score / (norm(item) * norm(h.ID))
	}
	slices.SortFunc(out, better)
	return out
}

// similarKey returns the digest of what an answer of Similar depends on but
// for the time, which decides only the best sellers of a stream's window: an
// answer that holds places for them is not stored.
func (p *Pipeline) similarKey(req SimilarRequest, out *unsold) cache.Key {
	b := binary.AppendUvarint(appendStr(appendStr(p.bundleKey(out), "similar"), req.Item), uint64(req.K))
	return sha256.Sum256(appendSet(b, req.Exclude))
}
