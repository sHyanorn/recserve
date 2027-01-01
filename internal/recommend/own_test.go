package recommend

import (
	"cmp"
	"context"
	"errors"
	"fmt"
	"math"
	"math/rand/v2"
	"slices"
	"testing"
	"time"

	"github.com/sHyanorn/recserve/internal/bundle"
	"github.com/sHyanorn/recserve/internal/cache"
	"github.com/sHyanorn/recserve/internal/onnx"
	"github.com/sHyanorn/recserve/internal/onnx/onnxtest"
)

// ownRow gives b weights for own items that a test can work out by hand:
// each item's norm less its events, by scale, with a bias.
func ownRow(p *Pipeline, scale, bias float32) {
	row := make([]float32, nf+2)
	row[3], row[nf], row[nf+1] = scale, -scale, bias
	p.Bundle.Own = row
}

// againRow gives b, whose own items are weighed by ownRow, a share of
// customers who bought an item again, drawn for each item, and its weight.
func againRow(b *bundle.Bundle, r *rand.Rand) {
	b.Again = make([]float32, b.ItemCount+1)
	for i := range b.Again {
		b.Again[i] = -4 * r.Float32()
	}
	b.Own = slices.Insert(b.Own, nf+1, r.Float32())
}

// With OwnAuto the ten places hold the likeliest of the user's own items and
// the others together: the own ones first, by their scores, as many as stand
// among the k best of both kinds in a plain sort, at most Own, none of them
// excluded; the others are the first of the answer without own, in order.
func TestOwnAutoIsAPlainSort(t *testing.T) {
	r := rand.New(rand.NewPCG(11, 0))
	ctx := context.Background()
	shown, filled, alone := 0, 0, 0
	for c := range 300 {
		p, err := randomPipeline(r, 2+r.IntN(40), 3)
		if err != nil {
			t.Fatal(err)
		}
		p.rankWith = positionRanker(1, 0) // 0 to 6
		ownRow(p, r.Float32(), 6*r.Float32())
		if c%2 == 1 {
			againRow(p.Bundle, r)
		}
		if c%4 == 0 { // by the events alone, so that many are equal
			p.Bundle.Own[3] = 0
		}
		req := Request{User: fmt.Sprint("u", r.IntN(3)), K: MaxK, TS: int64(r.IntN(110)), Exclude: []string{fmt.Sprint("i", 1+r.IntN(p.Bundle.ItemCount))}}
		if isStranger(t, p, req) {
			continue
		}
		without, err := p.Recommend(ctx, req)
		if err != nil {
			t.Fatal(err)
		}
		hist, times, err := p.History.Before(ctx, req.User, req.TS, 0)
		if err != nil {
			t.Fatal(err)
		}
		last := map[string]int64{}
		for i, raw := range hist {
			last[raw] = times[i]
		}
		type scored struct {
			Item
			row int32
		}
		var all []scored
		for _, it := range naiveOwn(p.Bundle, hist, req.Exclude, len(hist)) { // its score is the number of events
			id, _ := p.Bundle.Lookup(it.ID)
			var square float64
			for _, x := range p.Bundle.Vectors.Row(id) {
				square += float64(x) * float64(x)
			}
			w := p.Bundle.Own // in the order of the service's sum, so that ties are ties
			it.Score = float64(w[nf])*math.Log1p(it.Score) + float64(w[len(w)-1])
			if again := p.Bundle.Again; again != nil {
				it.Score += float64(w[nf+1]) * float64(again[id])
			}
			it.Score += float64(w[3]) * float64(float32(math.Sqrt(square)))
			all = append(all, scored{it, id})
		}
		for _, it := range without.Items {
			id, _ := p.Bundle.Lookup(it.ID)
			all = append(all, scored{it, id})
		}
		slices.SortStableFunc(all, func(a, b scored) int { // of equals the others first, of own ones the latest, then the lower row
			switch c := cmp.Compare(b.Score, a.Score); {
			case c != 0 || a.Own == b.Own:
				if a.Own {
					c = cmp.Or(c, cmp.Compare(last[b.ID], last[a.ID]))
				}
				return cmp.Or(c, cmp.Compare(a.row, b.row))
			case a.Own:
				return 1
			default:
				return -1
			}
		})
		req.K, req.OwnAuto = 1+r.IntN(20), true
		req.Own = r.IntN(req.K + 1)
		if without.Ranking != RankedByRanker { // no candidate was left to rank, and own items take every place (D482)
			alone++
		}
		resp, err := p.Recommend(ctx, req)
		if err != nil {
			t.Fatal(err)
		}
		var own []scored
		for _, s := range all[:min(req.K, len(all))] {
			if s.Own && len(own) < req.Own {
				own = append(own, s)
			}
		}
		shown += len(own)
		for i, s := range own {
			if i >= len(resp.Items) || resp.Items[i].ID != s.ID || !resp.Items[i].Own || math.Abs(resp.Items[i].Score-s.Score) > 1e-6 {
				t.Fatalf("case %d, own %d of %d: %v, want first %v", c, req.Own, req.K, resp.Items, own)
			}
		}
		rest := resp.Items[len(own):]
		if want := without.Items[:min(req.K-len(own), len(without.Items))]; !slices.Equal(rest, want) {
			t.Fatalf("case %d, own %d of %d: after %d own items %v, want %v", c, req.Own, req.K, len(own), rest, want)
		}
		filled += len(rest)
	}
	if shown < 100 || filled < 100 || alone < 10 {
		t.Errorf("%d own items and %d others shown, %d cases with own items alone: the cases say little", shown, filled, alone)
	}
}

// checkOwnAcrossSwaps asks for own items with OwnAuto while bundles a and b,
// which hold most items at other places, take turns, and returns the first
// answer that is not of the version it names, and how many own items the
// answers showed. broken gives b the shares of a, place by place.
func checkOwnAcrossSwaps(t *testing.T, broken bool) (int, error) {
	st := newSwapTest(t, onnxtest.Model(t, "linear_ranker.onnx"), "")
	t.Cleanup(func() {
		if err := st.live.Close(); err != nil {
			t.Error(err)
		}
	})
	weigh := func(b *bundle.Bundle, version string) {
		r := rand.New(rand.NewPCG(15, uint64(version[0])))
		b.Own = make([]float32, nf+2)
		b.Own[nf], b.Own[nf+1] = 1, 100 // above every other item
		againRow(b, r)
	}
	for v, ref := range st.refs {
		weigh(ref.Bundle, v)
	}
	r, shown := rand.New(rand.NewPCG(16, 0)), 0
	for i := range 6 {
		v := []string{"b", "a"}[i%2]
		if _, err := st.live.Swap(func() (*Pipeline, error) {
			p, err := st.prepare(v)()
			if err == nil {
				weigh(p.Bundle, v)
				if broken && v == "b" {
					p.Bundle.Again = st.refs["a"].Bundle.Again
				}
			}
			return p, err
		}); err != nil {
			return shown, err
		}
		for range 100 {
			req := Request{User: fmt.Sprint("u", r.IntN(swapUsers)), K: 10, Own: 10, OwnAuto: true, TS: int64(50 + r.IntN(60))}
			resp, err := st.live.Recommend(context.Background(), req)
			if err == nil && resp.ModelVersion != v {
				err = fmt.Errorf("served by %s, want %s", resp.ModelVersion, v)
			}
			if err == nil {
				err = st.check(req, resp)
			}
			if err != nil {
				return shown, err
			}
			for _, it := range resp.Items {
				if it.Own {
					shown++
				}
			}
		}
	}
	return shown, nil
}

// An own item is scored by the share that the bundle of the answer has for
// it, also after a swap to one that numbers the items otherwise.
func TestOwnAutoAcrossSwaps(t *testing.T) {
	if err := onnx.Init(onnxtest.Lib(t)); err != nil {
		t.Fatal(err)
	}
	if shown, err := checkOwnAcrossSwaps(t, false); err != nil || shown < 100 {
		t.Fatalf("%d own items shown: %v", shown, err)
	}
	if _, err := checkOwnAcrossSwaps(t, true); err == nil {
		t.Fatal("broken variant (the shares of the other bundle) passed")
	}
}

// Retrieval scores say nothing of how likely an item is, so without the
// ranker's half of the places go to the items with the most events, and so
// they do in a bundle without a ranker, which has no own.npy. A bundle with
// a ranker lacks it where nobody bought an item again, and shows no own item.
func TestOwnAutoWithoutAScale(t *testing.T) {
	r := rand.New(rand.NewPCG(12, 0))
	p, err := randomPipeline(r, 400, 3) // so many items that u0 has not bought all of them
	if err != nil {
		t.Fatal(err)
	}
	ask := func(own int, auto bool) []Item {
		t.Helper()
		resp, err := p.Recommend(context.Background(), Request{User: "u0", K: 9, Own: own, OwnAuto: auto, TS: 100})
		if err != nil {
			t.Fatal(err)
		}
		return resp.Items
	}
	asked := 0
	failing := rankFunc(func(context.Context, []float32) ([]float32, error) { asked++; return nil, errors.New("down") })
	for what, rk := range map[string]Ranker{"no ranker": nil, "a failing ranker": failing} {
		p.rankWith = rk
		ownRow(p, 1, 0)
		if got, want := ask(9, true), ask(4, false); !slices.Equal(got, want) {
			t.Errorf("%s: %v, want %v", what, got, want)
		}
		if got, want := ask(2, true), ask(2, false); !slices.Equal(got, want) { // an arm's bound
			t.Errorf("%s, at most 2: %v, want %v", what, got, want)
		}
		p.Bundle.Own = nil
		places := 0
		if rk == nil {
			places = 4
		}
		if got, want := ask(9, true), ask(places, false); !slices.Equal(got, want) {
			t.Errorf("%s and no own.npy: %v, want %v", what, got, want)
		}
	}
	if asked == 0 {
		t.Error("the failing ranker was not asked")
	}
	p.rankWith = linearRanker
	if got, want := ask(9, true), ask(0, false); !slices.Equal(got, want) {
		t.Errorf("no own.npy: %v, want %v", got, want)
	}
}

// An answer to "auto" and one to a number of places are two entries of the
// cache.
func TestOwnAutoIsInTheCacheKey(t *testing.T) {
	r := rand.New(rand.NewPCG(13, 0))
	p, err := randomPipeline(r, 40, 3)
	if err != nil {
		t.Fatal(err)
	}
	p.rankWith, p.Cache = linearRanker, cache.New[Response](10, time.Hour)
	ownRow(p, 1, 0)
	for _, auto := range []bool{false, true, false, true} {
		req := Request{User: "u0", K: 5, Own: 5, OwnAuto: auto, TS: 100}
		cached, err := p.Recommend(context.Background(), req)
		if err != nil {
			t.Fatal(err)
		}
		q := *p
		q.Cache = nil
		fresh, err := q.Recommend(context.Background(), req)
		if err != nil {
			t.Fatal(err)
		}
		if !slices.Equal(cached.Items, fresh.Items) {
			t.Errorf("auto %v: %v from the cache, %v without it", auto, cached.Items, fresh.Items)
		}
	}
}
