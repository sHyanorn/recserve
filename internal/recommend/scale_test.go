package recommend

import (
	"context"
	"encoding/json"
	"fmt"
	"math"
	"math/rand/v2"
	"os"
	"slices"
	"strconv"
	"strings"
	"testing"

	"github.com/sHyanorn/recserve/internal/shard"
	"github.com/sHyanorn/recserve/internal/vec"
)

// The scale stage's checks in process (docs/BENCHMARK_PROTOCOL.md, Scale
// (G19 R1, D073)) on a synthetic catalogue: RECSERVE_DATA holds its splits as
// RECSERVE_CATEGORY (Synth), RECSERVE_BUNDLE its bundle.

// scaleConfig is the gateway's in the scale stage: -shard-mode hnsw with
// the default HNSW settings, ef 400, two shards, each graph built by one
// worker, as a replica builds it.
func scaleConfig() shard.Config {
	c := shard.DefaultConfig
	c.Mode = shard.HNSW
	return c
}

// TestScaleGate is the gate of the scale stage. It runs when
// RECSERVE_GATEWAY names a gateway serving RECSERVE_BUNDLE on annshard
// replicas in HNSW mode, every stage budget off, with the train and valid
// splits of RECSERVE_DATA preloaded: the gateway answers the requests of
// test events 0 to 999, in time order, with the items, in order, that the
// pipeline in process gives over the same bundle and histories with the
// shards built in process by scaleConfig, and degrades none. A budget of
// 0 is none. With
// RECSERVE_GATE_WORKERS set, the shards in process are built with that many
// workers, the broken variant: their graphs differ from the replicas'.
func TestScaleGate(t *testing.T) {
	g := gateway{api: os.Getenv("RECSERVE_GATEWAY")}
	if g.api == "" {
		t.Skip("RECSERVE_GATEWAY not set")
	}
	rd := loadRealData(t)
	cfg := scaleConfig()
	if w := os.Getenv("RECSERVE_GATE_WORKERS"); w != "" {
		n, err := strconv.Atoi(w)
		if err != nil {
			t.Fatal(err)
		}
		cfg.HNSW.Workers = n
	}
	s, err := shard.Build(rd.bundle.Vectors, cfg)
	if err != nil {
		t.Fatal(err)
	}
	test := byTime(rd.test)
	if len(test) < 1000 {
		t.Fatalf("%d test events, want at least 1,000", len(test))
	}
	t.Logf("largest score difference %g", g.compare(t, whole(New(rd.bundle, rd.store, s)), test[:1000]))
}

// recallQuery is the vector retrieval of one request: its user vector and
// the items it leaves out.
type recallQuery struct {
	uv   []float32
	seen map[int32]bool
}

// recallKs are the cuts of vector-source recall; VectorTop is the last.
var recallKs = []int{10, 100, VectorTop}

// recallRows returns, for each query, its recall at each of recallKs of
// approx against exact, each searching for VectorTop items, in the order
// of recallKs (recallAt: tie-tolerant, as R2 defines it).
func recallRows(qs []recallQuery, exact, approx func(recallQuery) ([]vec.Hit, error)) ([][]float64, error) {
	rows := make([][]float64, len(qs))
	for i, q := range qs {
		truth, err := exact(q)
		if err != nil {
			return nil, err
		}
		got, err := approx(q)
		if err != nil {
			return nil, err
		}
		rows[i] = make([]float64, len(recallKs))
		for j, k := range recallKs {
			rows[i][j] = recallAt(got, truth, k)
		}
	}
	return rows, nil
}

// selfCheck fails unless search, which should be exact search again, gives
// recall 1 against exact at every cut for every query: the check, run
// before every measurement, that the recall code reads the searches it is
// given and finds no loss where there is none.
func selfCheck(qs []recallQuery, exact, search func(recallQuery) ([]vec.Hit, error)) error {
	rows, err := recallRows(qs, exact, search)
	if err != nil {
		return err
	}
	for i, r := range rows {
		for j, v := range r {
			if v != 1 {
				return fmt.Errorf("query %d: exact against exact gives recall@%d %.4f, want 1", i, recallKs[j], v)
			}
		}
	}
	return nil
}

// interval is a mean over requests and its paired bootstrap 95% interval.
type interval struct {
	Mean float64 `json:"mean"`
	Lo   float64 `json:"lo"`
	Hi   float64 `json:"hi"`
}

// bootstrap returns the mean of each column of rows and its 95% interval
// from resamples of the rows, drawn with replacement by a PCG seeded with
// seed; each resample takes the same rows for every column, so the
// columns' intervals are paired. The interval's ends are the resampled
// means at ranks ⌊0.025 n⌋ and ⌈0.975 n⌉ − 1 of n sorted.
func bootstrap(rows [][]float64, resamples int, seed uint64) []interval {
	cols := len(rows[0])
	out := make([]interval, cols)
	means := make([][]float64, cols)
	for c := range cols {
		var s float64
		for _, r := range rows {
			s += r[c]
		}
		out[c].Mean = s / float64(len(rows))
		means[c] = make([]float64, resamples)
	}
	rng := rand.New(rand.NewPCG(seed, 0))
	sum := make([]float64, cols)
	for b := range resamples {
		clear(sum)
		for range rows {
			r := rows[rng.IntN(len(rows))]
			for c := range cols {
				sum[c] += r[c]
			}
		}
		for c := range cols {
			means[c][b] = sum[c] / float64(len(rows))
		}
	}
	lo, hi := int(math.Floor(0.025*float64(resamples))), int(math.Ceil(0.975*float64(resamples)))-1
	for c := range cols {
		slices.Sort(means[c])
		out[c].Lo, out[c].Hi = means[c][lo], means[c][hi]
	}
	return out
}

// agreement is the share of the first k items of a that are among the
// first k of b, by ID; 1 when both are empty.
func agreement(a, b []Item, k int) float64 {
	a, b = a[:min(k, len(a))], b[:min(k, len(b))]
	if len(a) == 0 && len(b) == 0 {
		return 1
	}
	in := make(map[string]bool, len(b))
	for _, it := range b {
		in[it.ID] = true
	}
	n := 0
	for _, it := range a {
		if in[it.ID] {
			n++
		}
	}
	return float64(n) / float64(max(len(a), len(b)))
}

// recallResult is what TestScaleRecall writes.
type recallResult struct {
	Bundle    string                `json:"bundle"`
	Events    int                   `json:"events"`      // the first test events, in time order
	Queries   int                   `json:"queries"`     // those with a user vector
	Resamples int                   `json:"resamples"`   // of the bootstrap, seeded with 1
	Served    int                   `json:"served_ef"`   // the ef of the final lists' agreement
	Recall    map[string][]interval `json:"recall"`      // by ef, at recallKs
	Agreement interval              `json:"agreement"`   // top-10 of the final lists, HNSW at Served against exact, over Events
	Config    shard.Config          `json:"hnsw_config"` // Ef is Served
}

// TestScaleRecall measures the recall loss of the scale stage, untimed,
// when RECSERVE_RECALL_OUT names the JSON file to write: on the first
// RECSERVE_RECALL_EVENTS (10,000) test events in time order, the
// vector-source recall at recallKs of HNSW over two shards (scaleConfig)
// against exact search over two shards, at ef 100, 200, 400 and 800, for
// the requests with a user vector; and the share of the top 10 of the
// pipeline's final list that HNSW at ef 400 and exact search have in
// common, for every request. Means with paired bootstrap 95% intervals
// over requests, 1,000 resamples, seed 1. The exact search is first
// checked against itself (selfCheck).
func TestScaleRecall(t *testing.T) {
	out := os.Getenv("RECSERVE_RECALL_OUT")
	if out == "" {
		t.Skip("RECSERVE_RECALL_OUT not set")
	}
	n := 10_000
	if v := os.Getenv("RECSERVE_RECALL_EVENTS"); v != "" {
		var err error
		if n, err = strconv.Atoi(v); err != nil {
			t.Fatal(err)
		}
	}
	rd := loadRealData(t)
	ctx := context.Background()
	exactCfg := shard.DefaultConfig
	exactCfg.Mode = shard.Exact
	es, err := shard.Build(rd.bundle.Vectors, exactCfg)
	if err != nil {
		t.Fatal(err)
	}
	hs, err := shard.Build(rd.bundle.Vectors, scaleConfig())
	if err != nil {
		t.Fatal(err)
	}
	test := byTime(rd.test)
	test = test[:min(n, len(test))]
	var qs []recallQuery
	for _, r := range test {
		raw, _, err := rd.store.Before(ctx, r.User, r.TS, 0)
		if err != nil {
			t.Fatal(err)
		}
		hist := internalIDs(rd.bundle, raw)
		uv, err := rd.bundle.UserVector(ctx, hist)
		if err != nil {
			t.Fatal(err)
		}
		if uv == nil {
			continue
		}
		seen := make(map[int32]bool, len(hist))
		for _, id := range hist {
			seen[id] = true
		}
		qs = append(qs, recallQuery{uv, seen})
	}
	if len(qs) == 0 {
		t.Fatal("no request has a user vector")
	}
	exact := func(q recallQuery) ([]vec.Hit, error) { return es.SearchAll(ctx, q.uv, VectorTop, q.seen) }
	if err := selfCheck(qs, exact, exact); err != nil {
		t.Fatal(err)
	}
	res := recallResult{Bundle: rd.bundle.ModelVersion, Events: len(test), Queries: len(qs), Resamples: 1000,
		Served: scaleConfig().Ef, Recall: map[string][]interval{}, Config: scaleConfig()}
	for _, ef := range []int{100, 200, 400, 800} {
		h := hs.WithEf(ef)
		rows, err := recallRows(qs, exact, func(q recallQuery) ([]vec.Hit, error) { return h.SearchAll(ctx, q.uv, VectorTop, q.seen) })
		if err != nil {
			t.Fatal(err)
		}
		res.Recall[strconv.Itoa(ef)] = bootstrap(rows, res.Resamples, 1)
		t.Logf("ef %d: recall@%v %+v", ef, recallKs, res.Recall[strconv.Itoa(ef)])
	}
	pe, ph := New(rd.bundle, rd.store, es), New(rd.bundle, rd.store, hs)
	rows := make([][]float64, len(test))
	for i, r := range test {
		req := Request{User: r.User, K: 10, TS: r.TS}
		a, err := ph.Recommend(ctx, req)
		if err != nil {
			t.Fatal(err)
		}
		b, err := pe.Recommend(ctx, req)
		if err != nil {
			t.Fatal(err)
		}
		rows[i] = []float64{agreement(a.Items, b.Items, 10)}
	}
	res.Agreement = bootstrap(rows, res.Resamples, 1)[0]
	t.Logf("top-10 agreement %+v", res.Agreement)
	data, err := json.MarshalIndent(res, "", "  ")
	if err != nil {
		t.Fatal(err)
	}
	if err := os.WriteFile(out, append(data, '\n'), 0o644); err != nil {
		t.Fatal(err)
	}
}

// TestRecallCode runs the recall code on small random vectors: exact
// search against itself passes selfCheck; a search that drops its top hit,
// the broken variant, fails it and loses recall at every cut.
func TestRecallCode(t *testing.T) {
	const n, dim = 600, 8
	rng := rand.New(rand.NewPCG(3, 0))
	data := make([]float32, (n+1)*dim)
	for i := dim; i < len(data); i++ {
		data[i] = float32(rng.NormFloat64())
	}
	m, err := vec.NewMatrix(dim, data)
	if err != nil {
		t.Fatal(err)
	}
	ex := shard.DefaultConfig
	es, err := shard.Build(m, ex)
	if err != nil {
		t.Fatal(err)
	}
	ctx := context.Background()
	qs := make([]recallQuery, 50)
	for i := range qs {
		q := make([]float32, dim)
		for j := range q {
			q[j] = float32(rng.NormFloat64())
		}
		qs[i] = recallQuery{q, map[int32]bool{int32(i + 1): true}}
	}
	exact := func(q recallQuery) ([]vec.Hit, error) { return es.SearchAll(ctx, q.uv, VectorTop, q.seen) }
	if err := selfCheck(qs, exact, exact); err != nil {
		t.Fatal(err)
	}
	dropTop := func(q recallQuery) ([]vec.Hit, error) {
		h, err := exact(q)
		return h[1:], err
	}
	err = selfCheck(qs, exact, dropTop)
	if err == nil || !strings.Contains(err.Error(), "want 1") {
		t.Fatalf("selfCheck on a search that drops its top hit: %v, want a failure", err)
	}
	rows, err := recallRows(qs, exact, dropTop)
	if err != nil {
		t.Fatal(err)
	}
	for j, iv := range bootstrap(rows, 200, 1) {
		if !(iv.Mean < 1 && iv.Lo <= iv.Mean && iv.Mean <= iv.Hi) {
			t.Fatalf("recall@%d of the broken search: %+v, want below 1 inside its interval", recallKs[j], iv)
		}
	}
}

// TestBootstrap checks the interval on rows with known answers: a constant
// column has an interval of width 0, and the columns of a resample are
// paired: a column that is another plus 1 has the other's interval plus 1.
func TestBootstrap(t *testing.T) {
	rows := make([][]float64, 40)
	for i := range rows {
		x := float64(i % 7)
		rows[i] = []float64{0.5, x, x + 1}
	}
	iv := bootstrap(rows, 1000, 1)
	if iv[0] != (interval{0.5, 0.5, 0.5}) {
		t.Fatalf("constant column: %+v", iv[0])
	}
	if d := math.Abs(iv[2].Lo - iv[1].Lo - 1); d > 1e-12 || math.Abs(iv[2].Hi-iv[1].Hi-1) > 1e-12 {
		t.Fatalf("paired columns: %+v and %+v", iv[1], iv[2])
	}
	if !(iv[1].Lo < iv[1].Mean && iv[1].Mean < iv[1].Hi) {
		t.Fatalf("interval %+v does not hold its mean", iv[1])
	}
	if agreement([]Item{{ID: "a"}, {ID: "b"}}, []Item{{ID: "b"}, {ID: "c"}}, 10) != 0.5 || agreement(nil, nil, 10) != 1 {
		t.Fatal("agreement")
	}
}
