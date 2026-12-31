package recommend

import (
	"cmp"
	"context"
	"fmt"
	"math"
	"math/rand/v2"
	"slices"
	"testing"

	"github.com/sHyanorn/recserve/internal/bundle"
	"github.com/sHyanorn/recserve/internal/bundle/bundletest"
	"github.com/sHyanorn/recserve/internal/history"
	"github.com/sHyanorn/recserve/internal/onnx"
	"github.com/sHyanorn/recserve/internal/onnx/onnxtest"
	"github.com/sHyanorn/recserve/internal/shard"
	"github.com/sHyanorn/recserve/internal/vec"
)

// randomPipeline builds a bundle of n items with random vectors (some zero),
// co-occurrence rows and popularity list, and a store with random histories.
func randomPipeline(r *rand.Rand, n, users int) (*Pipeline, error) {
	const dim = 4
	data := make([]float32, (n+1)*dim)
	for i := dim; i < len(data); i++ {
		if r.IntN(10) > 0 {
			data[i] = float32(r.IntN(7) - 3)
		}
	}
	m, err := vec.NewMatrix(dim, data)
	if err != nil {
		return nil, err
	}
	ids := make([]string, n+1)
	for i := 1; i <= n; i++ {
		ids[i] = fmt.Sprint("i", i)
	}
	cooc := make([]int32, (n+1)*bundle.CoocWidth)
	for i := 1; i <= n; i++ {
		for j := range r.IntN(8) {
			cooc[i*bundle.CoocWidth+j] = int32(1 + r.IntN(n))
		}
	}
	popular := make([]int32, r.IntN(n))
	for i := range popular {
		popular[i] = int32(1 + r.IntN(n))
	}
	b := bundle.New(bundle.Manifest{ModelVersion: "t", ItemCount: n, Dim: dim, MaxSeqLen: 5}, ids, m, cooc, bundletest.Counts(cooc), popular)
	store := history.NewMemory(0)
	var events []history.Event
	for u := range users {
		for e := range r.IntN(300) {
			item := fmt.Sprint("i", 1+r.IntN(n+2)) // the last two are unknown to the bundle
			ts := int64(r.IntN(100))
			events = append(events, history.Event{ID: uint64(u<<20 | e), User: fmt.Sprint("u", u), Item: item, TS: ts})
		}
	}
	if err := store.Append(context.Background(), events); err != nil {
		return nil, err
	}
	return newLocal(b, store, shard.DefaultConfig)
}

// naiveOwn returns the n items of a history that b knows and exclude does not
// hold with the most events, the latest first among equals.
func naiveOwn(b *bundle.Bundle, hist, exclude []string, n int) []Item {
	var own []Item
	for i, raw := range hist {
		if _, ok := b.Lookup(raw); !ok || slices.Contains(exclude, raw) || slices.Contains(hist[i+1:], raw) {
			continue // each item at its last event
		}
		events := 0
		for _, other := range hist {
			if other == raw {
				events++
			}
		}
		at := slices.IndexFunc(own, func(it Item) bool { return it.Score <= float64(events) })
		if at < 0 {
			at = len(own)
		}
		own = slices.Insert(own, at, Item{ID: raw, Score: float64(events), Own: true})
	}
	return own[:min(n, len(own))]
}

// checkProperty2 returns the first response whose first items are not the
// request's own items as naiveOwn gives them, or whose others are not the
// first of the longest answer without own, hold an item from the user's history
// before the request (or the request's exclusions) or repeat an item; rk, if not nil, ranks the candidates, and f, if not nil, makes
// stages fail. When the stored history is unavailable, the history is the
// request's recent items (property 10).
func checkProperty2(seed uint64, cases int, broken bool, rk Ranker, f *fault) error {
	r := rand.New(rand.NewPCG(seed, 0))
	ctx := context.Background()
	for c := range cases {
		p, err := randomPipeline(r, 2+r.IntN(40), 3)
		if err != nil {
			return err
		}
		p.skipSeenFilter, p.rankWith = broken, rk
		if f != nil {
			p.stall = f.stall
		}
		for range 10 {
			user := fmt.Sprint("u", r.IntN(4))
			ts := int64(r.IntN(110))
			exclude := []string{fmt.Sprint("i", 1+r.IntN(p.Bundle.ItemCount)), "unknown"}
			recent := randomRecent(r, p.Bundle.ItemCount)
			k := 1 + r.IntN(MaxK)
			req := Request{User: user, K: MaxK, TS: ts, Exclude: exclude, Recent: recent}
			without, err := p.Recommend(ctx, req)
			if err != nil {
				return err
			}
			req.K, req.Own = k, r.IntN(k+1)
			resp, err := p.Recommend(ctx, req)
			if err != nil {
				return err
			}
			hist := recent
			if !slices.Contains(resp.Degraded, HistoryUnavailable) {
				// Everything stored for the user before ts.
				if hist, _, err = p.History.Before(ctx, user, ts, 0); err != nil {
					return err
				}
			}
			own := naiveOwn(p.Bundle, hist, exclude, req.Own)
			if len(resp.Items) < len(own) || !slices.Equal(resp.Items[:len(own)], own) {
				return fmt.Errorf("case %d: %s at ts %d, own %d: got %v, want first %v", c, user, ts, req.Own, resp.Items, own)
			}
			rest := resp.Items[len(own):]
			if want := without.Items[:min(k-len(own), len(without.Items))]; !slices.Equal(rest, want) {
				return fmt.Errorf("case %d: %s at ts %d, own %d of %d: the others are %v, without own %v", c, user, ts, req.Own, k, rest, want)
			}
			banned := map[string]bool{exclude[0]: true}
			for _, raw := range hist {
				banned[raw] = true
			}
			got := map[string]bool{}
			for _, it := range rest {
				if banned[it.ID] {
					return fmt.Errorf("case %d: %s at ts %d got seen item %s", c, user, ts, it.ID)
				}
				if got[it.ID] {
					return fmt.Errorf("case %d: item %s twice", c, it.ID)
				}
				got[it.ID] = true
			}
		}
	}
	return nil
}

func TestProperty2NoSeenOrRepeatedItems(t *testing.T) {
	if err := checkProperty2(1, 300, false, nil, nil); err != nil {
		t.Fatal(err)
	}
}

func TestProperty2CatchesBrokenVariant(t *testing.T) {
	if err := checkProperty2(1, 300, true, nil, nil); err == nil {
		t.Fatal("the check passed a pipeline without the seen filter")
	}
}

// A ranker that gives every candidate the same score leaves them in the order
// of their IDs, each with that score.
func TestEqualScoresGoToTheLowerID(t *testing.T) {
	r := rand.New(rand.NewPCG(9, 9))
	for c := range 50 {
		p, err := randomPipeline(r, 2+r.IntN(40), 3)
		if err != nil {
			t.Fatal(err)
		}
		p.rankWith = positionRanker(0, 7)
		req := Request{User: fmt.Sprint("u", r.IntN(3)), K: 1 + r.IntN(MaxK), TS: int64(r.IntN(110))}
		if isStranger(t, p, req) {
			continue
		}
		resp, err := p.Recommend(context.Background(), req)
		if err != nil {
			t.Fatal(err)
		}
		var last int32
		for _, it := range resp.Items {
			id, _ := p.Bundle.Lookup(it.ID)
			if it.Score != 7 || id <= last {
				t.Fatalf("case %d: %v, want scores of 7 and rising IDs", c, resp.Items)
			}
			last = id
		}
	}
}

func TestRejectsBadKAndOwn(t *testing.T) {
	p, err := randomPipeline(rand.New(rand.NewPCG(1, 1)), 5, 1)
	if err != nil {
		t.Fatal(err)
	}
	for _, k := range []int{0, -1, MaxK + 1} {
		if _, err := p.Recommend(context.Background(), Request{User: "u0", K: k, TS: 50}); err == nil {
			t.Errorf("k=%d accepted", k)
		}
	}
	for _, own := range []int{-1, 6} {
		if _, err := p.Recommend(context.Background(), Request{User: "u0", K: 5, Own: own, TS: 50}); err == nil {
			t.Errorf("own=%d of 5 accepted", own)
		}
	}
}

// A history whose items all have zero vectors (no training data) gives no
// user vector, so popularity decides instead of arbitrary zero scores.
func TestZeroVectorHistoryFallsBackToPopularity(t *testing.T) {
	m := matrix(t, 2, []float32{0, 0, 0, 0, 1, 0, 0, 1})
	b := bundle.New(bundle.Manifest{ModelVersion: "t", ItemCount: 3, Dim: 2, MaxSeqLen: 5}, []string{"", "a", "b", "c"}, m, nil, nil, []int32{3, 2})
	store := storeWith(t, history.Event{ID: 1, User: "u", Item: "a", TS: 1})
	resp, err := newPipeline(t, b, store).Recommend(context.Background(), Request{User: "u", K: 2, TS: 2})
	if err != nil {
		t.Fatal(err)
	}
	if len(resp.Items) != 2 || resp.Items[0].ID != "c" || resp.Items[1].ID != "b" {
		t.Fatalf("got %v, want c then b", resp.Items)
	}
}

// The request path passes the request time to the store unchanged: an event
// at exactly that time is not history yet, so its item may be recommended.
func TestEventAtRequestTimeIsNotHistory(t *testing.T) {
	m := matrix(t, 2, []float32{0, 0, 1, 0, 0, 1})
	b := bundle.New(bundle.Manifest{ModelVersion: "t", ItemCount: 2, Dim: 2, MaxSeqLen: 5}, []string{"", "a", "b"}, m, nil, nil, []int32{1, 2})
	store := storeWith(t, history.Event{ID: 1, User: "u", Item: "a", TS: 5})
	resp, err := newPipeline(t, b, store).Recommend(context.Background(), Request{User: "u", K: 1, TS: 5})
	if err != nil {
		t.Fatal(err)
	}
	if len(resp.Items) != 1 || resp.Items[0].ID != "a" {
		t.Fatalf("got %v, want a (popular, and its event is not before ts)", resp.Items)
	}
}

func matrix(t testing.TB, dim int, data []float32) vec.Matrix {
	t.Helper()
	m, err := vec.NewMatrix(dim, data)
	if err != nil {
		t.Fatal(err)
	}
	return m
}

// newPipeline returns a pipeline over b and h with the default shards.
func newPipeline(t testing.TB, b *bundle.Bundle, h history.Store) *Pipeline {
	t.Helper()
	p, err := newLocal(b, h, shard.DefaultConfig)
	if err != nil {
		t.Fatal(err)
	}
	return p
}

func storeWith(t testing.TB, events ...history.Event) *history.Memory {
	t.Helper()
	s := history.NewMemory(0)
	if err := s.Append(context.Background(), events); err != nil {
		t.Fatal(err)
	}
	return s
}

// TestONNXEncoderMatchesMean compares two pipelines over the items of the
// test encoder mean.onnx, one computing user vectors with it and one with the
// mean in Go: every response must hold the same items with the same scores
// within 1e-6. Property 2 holds for the second pipeline (TestProperty2NoSeenOrRepeatedItems),
// so it holds for the first on these requests too.
func TestONNXEncoderMatchesMean(t *testing.T) {
	if err := onnx.Init(onnxtest.Lib(t)); err != nil {
		t.Fatal(err)
	}
	const n, seqLen = onnxtest.MeanItems, 5
	r := rand.New(rand.NewPCG(5, 6))
	m := matrix(t, onnxtest.MeanDim, onnxtest.MeanVectors())
	ids := make([]string, n+1)
	cooc := make([]int32, (n+1)*bundle.CoocWidth)
	for i := 1; i <= n; i++ {
		ids[i] = fmt.Sprint("i", i)
		for j := range r.IntN(5) {
			cooc[i*bundle.CoocWidth+j] = int32(1 + r.IntN(n))
		}
	}
	popular := []int32{3, 7, 1}
	man := bundle.Manifest{ModelVersion: "t", ItemCount: n, Dim: onnxtest.MeanDim, MaxSeqLen: seqLen}
	enc, err := onnx.NewEncoder(onnxtest.Model(t, "mean.onnx"), seqLen, onnxtest.MeanDim)
	if err != nil {
		t.Fatal(err)
	}
	withEncoder := bundle.New(man, ids, m, cooc, bundletest.Counts(cooc), popular)
	withEncoder.Encoder = enc
	t.Cleanup(func() {
		if err := withEncoder.Close(); err != nil {
			t.Error(err)
		}
	})
	var events []history.Event
	for u := range 20 {
		for e := range r.IntN(12) {
			events = append(events, history.Event{ID: uint64(u<<20 | e), User: fmt.Sprint("u", u), Item: fmt.Sprint("i", 1+r.IntN(n)), TS: int64(r.IntN(100))})
		}
	}
	store := storeWith(t, events...)
	viaMean := newPipeline(t, bundle.New(man, ids, m, cooc, bundletest.Counts(cooc), popular), store)
	viaONNX := newPipeline(t, withEncoder, store)
	ctx := context.Background()
	for c := range 300 {
		req := Request{User: fmt.Sprint("u", r.IntN(21)), K: 1 + r.IntN(n), TS: int64(r.IntN(110)), Exclude: []string{fmt.Sprint("i", 1+r.IntN(n))}}
		want, err := viaMean.Recommend(ctx, req)
		if err != nil {
			t.Fatal(err)
		}
		got, err := viaONNX.Recommend(ctx, req)
		if err != nil {
			t.Fatal(err)
		}
		same := len(got.Items) == len(want.Items)
		for i := 0; same && i < len(got.Items); i++ {
			same = got.Items[i].ID == want.Items[i].ID && math.Abs(got.Items[i].Score-want.Items[i].Score) <= 1e-6
		}
		if !same {
			t.Fatalf("case %d %+v: encoder %v, mean %v", c, req, got.Items, want.Items)
		}
	}
}

// An item's co-occurrence score is ln(1 + the sum of its counts beside the
// ten latest entries, those of the seed s from the latest over √(s + 1)), as
// docs/SPEC.md §8 writes it; a seed that comes twice counts twice.
func TestCoocScore(t *testing.T) {
	const n = 20
	ids := make([]string, n+1)
	cooc, counts := make([]int32, (n+1)*bundle.CoocWidth), make([]float32, (n+1)*bundle.CoocWidth)
	put := func(item, at int, partner int32, count float32) {
		cooc[item*bundle.CoocWidth+at], counts[item*bundle.CoocWidth+at] = partner, count
	}
	put(1, 0, 15, 7)
	put(1, 1, 16, 2)
	put(2, 0, 16, 5)
	put(3, 0, 17, 9)
	p := &Pipeline{Bundle: bundle.New(bundle.Manifest{ItemCount: n, Dim: 1}, ids, matrix(t, 1, make([]float32, n+1)), cooc, counts, nil)}
	hist := []int32{3, 1, 4, 4, 4, 4, 4, 4, 1, 4, 2} // item 1 is seeds 2 and 9, and item 3 comes before the ten latest
	hits, err := p.cooc(context.Background(), 0, hist)
	if err != nil {
		t.Fatal(err)
	}
	slices.SortFunc(hits, func(a, b vec.Hit) int { return cmp.Compare(a.ID, b.ID) })
	third, tenth := math.Sqrt(3), math.Sqrt(10)
	want := []vec.Hit{{ID: 15, Score: math.Log1p(7/third + 7/tenth)}, {ID: 16, Score: math.Log1p(5 + 2/third + 2/tenth)}}
	if !slices.Equal(hits, want) {
		t.Fatalf("hits %v, want %v", hits, want)
	}
}

// newLocal returns a pipeline over b and h with b's vectors in in-process
// shards built by cfg.
func newLocal(b *bundle.Bundle, h history.Store, cfg shard.Config) (*Pipeline, error) {
	s, err := shard.Build(b.Vectors, cfg)
	if err != nil {
		return nil, err
	}
	return whole(New(b, h, s)), nil
}

// whole returns p as a pipeline that reads the whole history of a user, for
// the tests of what a list makes of it; gate_test.go tests what is read.
func whole(p *Pipeline) *Pipeline {
	p.readAll = true
	return p
}

// readCounter is a store that records how many events each read returns.
type readCounter struct {
	history.Store
	read []int
}

func (s *readCounter) Before(ctx context.Context, user string, ts int64, n int) ([]string, []int64, error) {
	items, times, err := s.Store.Before(ctx, user, ts, n)
	s.read = append(s.read, len(items))
	return items, times, err
}

// A request reads its user's latest MaxRecent events, however many are
// stored.
func TestHistoryReadIsBounded(t *testing.T) {
	m := matrix(t, 2, []float32{0, 0, 1, 0, 0, 1})
	b := bundle.New(bundle.Manifest{ModelVersion: "t", ItemCount: 2, Dim: 2, MaxSeqLen: 5}, []string{"", "a", "b"}, m, nil, nil, []int32{1, 2})
	var events []history.Event
	for i := range 600 {
		events = append(events, history.Event{ID: uint64(i), User: "u", Item: []string{"a", "b"}[i%2], TS: int64(1 + i)})
	}
	store := &readCounter{Store: storeWith(t, events...)}
	if _, err := newPipeline(t, b, store).Recommend(context.Background(), Request{User: "u", K: 1, TS: 601}); err != nil {
		t.Fatal(err)
	}
	if !slices.Equal(store.read, []int{MaxRecent}) {
		t.Fatalf("the request read %v events of the 600 stored, want [%d]", store.read, MaxRecent)
	}
}
