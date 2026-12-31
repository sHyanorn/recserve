package bundle

import (
	"bufio"
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"maps"
	"math"
	"math/rand/v2"
	"os"
	"path/filepath"
	"slices"
	"strings"
	"testing"
	"time"

	"github.com/sHyanorn/recserve/internal/bundle/bundletest"
	"github.com/sHyanorn/recserve/internal/dataset"
	"github.com/sHyanorn/recserve/internal/fresh"
	"github.com/sHyanorn/recserve/internal/history"
	"github.com/sHyanorn/recserve/internal/npy"
	"github.com/sHyanorn/recserve/internal/onnx"
	"github.com/sHyanorn/recserve/internal/onnx/onnxtest"
	"github.com/sHyanorn/recserve/internal/vec"
)

// The test bundle has the items of the test encoder mean.onnx: item i's
// vector is (cos i, sin i) / i.
const testItems = bundletest.Items

func testVectors() []float32 { return onnxtest.MeanVectors() }

var (
	goldenLine  = bundletest.GoldenLine
	marshal     = bundletest.Marshal
	writeBundle = func(t *testing.T, edits ...editFunc) string { t.Helper(); return bundletest.Write(t, edits...) }
)

type editFunc = bundletest.Edit

// withEncoder makes the bundle use the named test model as its user encoder.
func withEncoder(t testing.TB, model string) editFunc {
	data := onnxtest.Model(t, model)
	return func(f map[string][]byte, m map[string]any) {
		f["user_encoder.onnx"] = data
		m["user_encoder"] = "onnx"
	}
}

// load loads dir and closes the bundle when the test ends.
func load(t *testing.T, dir string, opt Options) *Bundle {
	t.Helper()
	b, err := Load(dir, opt)
	if err != nil {
		t.Fatal(err)
	}
	t.Cleanup(func() {
		if err := b.Close(); err != nil {
			t.Error(err)
		}
	})
	return b
}

func initORT(t *testing.T) {
	t.Helper()
	if err := onnx.Init(onnxtest.Lib(t)); err != nil {
		t.Fatal(err)
	}
}

func TestLoad(t *testing.T) {
	b := load(t, writeBundle(t), Options{FirstTestTS: 101})
	if b.Encoder != nil {
		t.Fatal("a mean bundle has an encoder")
	}
	if id, ok := b.Lookup("item3"); !ok || id != 3 {
		t.Fatalf("Lookup(item3) = %d, %v", id, ok)
	}
	if got := b.CoocRow(1); !slices.Equal(got, []vec.Hit{{ID: 3, Score: 5}, {ID: 2, Score: 2}}) {
		t.Fatalf("CoocRow(1) = %v", got)
	}
	if len(b.CoocRow(2)) != 0 || len(b.Popular) != 2 {
		t.Fatalf("CoocRow(2) = %v, Popular = %v", b.CoocRow(2), b.Popular)
	}
}

// TestLoadONNX loads a bundle whose user encoder is mean.onnx; its golden
// cases are means computed in Go, so loading checks the encoder against
// them. After Close the encoder refuses to run.
func TestLoadONNX(t *testing.T) {
	initORT(t)
	b, err := Load(writeBundle(t, withEncoder(t, "mean.onnx")), Options{})
	if err != nil {
		t.Fatal(err)
	}
	if b.Encoder == nil {
		t.Fatal("no encoder")
	}
	ctx := context.Background()
	for _, h := range [][]int32{{4}, {1, 2, 3}, {12, 12, 7}} {
		got, err := b.UserVector(ctx, h)
		if err != nil {
			t.Fatal(err)
		}
		want := b.Vectors.Mean(h)
		for j := range want {
			if math.Abs(float64(got[j]-want[j])) > 1e-5 {
				t.Fatalf("history %v: encoder %v, mean %v", h, got, want)
			}
		}
	}
	if err := b.Close(); err != nil {
		t.Fatal(err)
	}
	if _, err := b.UserVector(ctx, []int32{1}); !errors.Is(err, onnx.ErrClosed) {
		t.Fatalf("after Close: %v", err)
	}
}

// foldInGolden gives the test bundle golden cases whose user vectors are
// those of fold_in.onnx, computed apart from it (onnxtest.FoldIn).
func foldInGolden(t *testing.T) editFunc {
	var lines string
	for _, h := range [][]int32{{1}, {2, 5}, {4, 4, 9}} {
		uv := onnxtest.FoldIn(h)
		lines += bundletest.GoldenLineOf(t, testVectors(), h, []float32{float32(uv[0]), float32(uv[1])})
	}
	return func(f map[string][]byte, _ map[string]any) { f["golden.jsonl"] = []byte(lines) }
}

// A bundle whose encoder is fold_in.onnx loads with golden cases from the
// fold-in; with the mean's graph in its place, the same cases fail.
func TestLoadFoldIn(t *testing.T) {
	initORT(t)
	load(t, writeBundle(t, withEncoder(t, "fold_in.onnx"), foldInGolden(t)), Options{})
	checkRejected(t, writeBundle(t, withEncoder(t, "mean.onnx"), foldInGolden(t)), Options{}, "user vector differs")
}

// With max_seq_len 3 the golden case of history 1, 1, 1, 2, 2 holds the
// mean of 1, 2, 2, so it passes only if the history is cut before the
// encoder runs.
func TestLoadONNXTruncates(t *testing.T) {
	initORT(t)
	load(t, writeBundle(t, withEncoder(t, "mean.onnx"), func(f map[string][]byte, m map[string]any) {
		m["max_seq_len"] = 3
		f["golden.jsonl"] = []byte(goldenLine(t, testVectors(), 3, []int32{1, 1, 1, 2, 2}))
	}), Options{})
}

// With max_seq_len 1 every encoder call takes one item, the load check's
// included.
func TestLoadONNXSeqLenOne(t *testing.T) {
	initORT(t)
	load(t, writeBundle(t, withEncoder(t, "mean.onnx"), func(f map[string][]byte, m map[string]any) {
		m["max_seq_len"] = 1
		f["golden.jsonl"] = []byte(goldenLine(t, testVectors(), 1, []int32{1}) + goldenLine(t, testVectors(), 1, []int32{2, 5}))
	}), Options{})
}

// An optional file on disk that the manifest does not list rejects the
// bundle, instead of being ignored.
func TestLoadRejectsUnlistedFile(t *testing.T) {
	for _, name := range optionalFiles {
		t.Run(name, func(t *testing.T) {
			dir := writeBundle(t, func(f map[string][]byte, _ map[string]any) { delete(f, name) })
			if err := os.WriteFile(filepath.Join(dir, name), []byte("x"), 0o644); err != nil {
				t.Fatal(err)
			}
			checkRejected(t, dir, Options{}, "not in the manifest")
		})
	}
}

// withVector sets one value of item 3's vector in items.npy.
func withVector(v float32) editFunc {
	return func(f map[string][]byte, _ map[string]any) {
		vs := testVectors()
		vs[3*2+1] = v
		f["items.npy"] = npy.Encode([]int{testItems + 1, 2}, vs, nil)
	}
}

func TestLoadRejects(t *testing.T) {
	cases := map[string]struct {
		edit editFunc
		opt  Options
		want string
	}{
		"cutoff equal": {nil, Options{FirstTestTS: 100}, "test period"},
		"cutoff after": {nil, Options{FirstTestTS: 50}, "test period"},
		"no cutoff":    {func(_ map[string][]byte, m map[string]any) { delete(m, "train_cutoff_ts") }, Options{}, "is required"},
		"cutoff zero":  {func(_ map[string][]byte, m map[string]any) { m["train_cutoff_ts"] = 0 }, Options{FirstTestTS: 101}, "is required"},
		"cutoff unit":  {nil, Options{FirstTestTS: 100_000}, "not in milliseconds"},
		"golden top": {func(f map[string][]byte, _ map[string]any) {
			f["golden.jsonl"] = editGolden(t, func(c map[string]any) {
				top := c["top10"].([]any)
				top[0], top[1] = top[1], top[0]
			})
		}, Options{}, "top-10"},
		"golden vector": {func(f map[string][]byte, _ map[string]any) {
			f["golden.jsonl"] = editGolden(t, func(c map[string]any) { c["user_emb"].([]any)[0] = 0.5 })
		}, Options{}, "user vector"},
		"golden short": {func(f map[string][]byte, _ map[string]any) {
			f["golden.jsonl"] = editGolden(t, func(c map[string]any) { c["top10"] = c["top10"].([]any)[:1] })
		}, Options{}, "10 top10"},
		"golden field": {func(f map[string][]byte, _ map[string]any) {
			f["golden.jsonl"] = editGolden(t, func(c map[string]any) { c["top_10"] = c["top10"] })
		}, Options{}, "unknown field"},
		"golden empty": {func(f map[string][]byte, _ map[string]any) { f["golden.jsonl"] = []byte("{}\n") }, Options{}, "needs a history"},
		"no golden":    {func(f map[string][]byte, _ map[string]any) { f["golden.jsonl"] = nil }, Options{}, "no cases"},
		"padding": {func(f map[string][]byte, _ map[string]any) {
			v := testVectors()
			v[0] = 1
			f["items.npy"] = npy.Encode([]int{testItems + 1, 2}, v, nil)
		}, Options{}, "padding"},
		"item count":  {func(_ map[string][]byte, m map[string]any) { m["item_count"] = 3 }, Options{}, "lines"},
		"vector nan":  {withVector(float32(math.NaN())), Options{}, "items.npy: non-finite"},
		"vector inf":  {withVector(float32(math.Inf(1))), Options{}, "items.npy: non-finite"},
		"vector -inf": {withVector(float32(math.Inf(-1))), Options{}, "items.npy: non-finite"},
		"vector dim": {func(f map[string][]byte, _ map[string]any) {
			f["items.npy"] = npy.Encode([]int{testItems + 1, 3}, make([]float32, (testItems+1)*3), nil)
		}, Options{}, "items.npy: shape [13 3], want [13 2]"},
		"manifest dim": {func(_ map[string][]byte, m map[string]any) { m["dim"] = 3 }, Options{}, "items.npy: shape [13 2], want [13 3]"},
		"vector dtype": {func(f map[string][]byte, _ map[string]any) {
			f["items.npy"] = npy.Encode([]int{testItems + 1, 2}, nil, make([]int64, (testItems+1)*2))
		}, Options{}, "items.npy: shape [13 2], want [13 2] float32"},
		"cooc width": {func(f map[string][]byte, _ map[string]any) {
			f["cooc_ids.npy"] = npy.Encode([]int{testItems + 1, CoocWidth - 1}, nil, make([]int64, (testItems+1)*(CoocWidth-1)))
		}, Options{}, "cooc_ids.npy: shape"},
		"cooc rows": {func(f map[string][]byte, _ map[string]any) {
			f["cooc_ids.npy"] = npy.Encode([]int{testItems + 2, CoocWidth}, nil, make([]int64, (testItems+2)*CoocWidth))
		}, Options{}, "cooc_ids.npy: shape"},
		"no cooc counts": {func(f map[string][]byte, _ map[string]any) { delete(f, "cooc_counts.npy") }, Options{}, "cooc_counts.npy"},
		"cooc counts of another shape": {func(f map[string][]byte, _ map[string]any) {
			f["cooc_counts.npy"] = npy.Encode([]int{testItems, CoocWidth}, make([]float32, testItems*CoocWidth), nil)
		}, Options{}, "cooc_counts.npy: shape"},
		"a cooc count below 0": {func(f map[string][]byte, _ map[string]any) {
			counts := make([]float32, (testItems+1)*CoocWidth)
			counts[7] = -1
			f["cooc_counts.npy"] = npy.Encode([]int{testItems + 1, CoocWidth}, counts, nil)
		}, Options{}, "cooc_counts.npy: count -1"},
		"cooc flat": {func(f map[string][]byte, _ map[string]any) {
			f["cooc_ids.npy"] = npy.Encode([]int{(testItems + 1) * CoocWidth}, nil, make([]int64, (testItems+1)*CoocWidth))
		}, Options{}, "cooc_ids.npy: shape"},
		"item pages of another shape": {func(f map[string][]byte, _ map[string]any) {
			f["similar.npy"] = npy.Encode([]int{testItems, CoocWidth}, nil, make([]int64, testItems*CoocWidth))
		}, Options{}, "similar.npy: shape"},
		"counts of customers of another shape": {func(f map[string][]byte, _ map[string]any) {
			f["behind.npy"] = npy.Encode([]int{testItems}, make([]float32, testItems), nil)
		}, Options{}, "behind.npy: shape"},
		"popular shape": {func(f map[string][]byte, _ map[string]any) {
			f["popular.npy"] = npy.Encode([]int{1, 2}, nil, []int64{3, 1})
		}, Options{}, "popular.npy: shape"},
		"duplicate id": {func(f map[string][]byte, _ map[string]any) {
			f["items.ids"] = []byte(strings.Replace(string(f["items.ids"]), "item2\n", "item1\n", 1))
		}, Options{}, "repeats"},
		"popular range":   {func(f map[string][]byte, _ map[string]any) { f["popular.npy"] = npy.Encode([]int{1}, nil, []int64{99}) }, Options{}, "out of range"},
		"popular zero":    {func(f map[string][]byte, _ map[string]any) { f["popular.npy"] = npy.Encode([]int{1}, nil, []int64{0}) }, Options{}, "padding ID"},
		"unknown encoder": {func(_ map[string][]byte, m map[string]any) { m["user_encoder"] = "rnn" }, Options{}, "unsupported"},
		"onnx, no model":  {func(_ map[string][]byte, m map[string]any) { m["user_encoder"] = "onnx" }, Options{}, "user_encoder.onnx missing"},
		"mean with model": {func(f map[string][]byte, _ map[string]any) { f["user_encoder.onnx"] = []byte("x") }, Options{}, "user_encoder.onnx listed"},
		"missing vector":  {func(f map[string][]byte, _ map[string]any) { delete(f, "items.npy") }, Options{}, "missing"},
	}
	for name, tc := range cases {
		t.Run(name, func(t *testing.T) {
			var edits []editFunc
			if tc.edit != nil {
				edits = append(edits, tc.edit)
			}
			checkRejected(t, writeBundle(t, edits...), tc.opt, tc.want)
		})
	}
	if _, err := Load(writeBundle(t), Options{FirstTestTS: 100}); !errors.Is(err, ErrCutoff) {
		t.Fatalf("cutoff error %v is not ErrCutoff", err)
	}
}

// TestLoadCutoffUnit checks the unit check at the times of the real data:
// the first event of recserve's test split, and seqrec-lab's temporal
// split's cutoff on the same data, in milliseconds and in seconds.
func TestLoadCutoffUnit(t *testing.T) {
	const firstTest, cutoff = 1658003248622, 1649219168790
	withCutoff := func(ts int64) editFunc {
		return func(_ map[string][]byte, m map[string]any) { m["train_cutoff_ts"] = ts }
	}
	load(t, writeBundle(t, withCutoff(cutoff)), Options{FirstTestTS: firstTest})
	checkRejected(t, writeBundle(t, withCutoff(cutoff/1000)), Options{FirstTestTS: firstTest}, "not in milliseconds")
	// At exactly 1/100 of the first test event the cutoff is accepted, and
	// below it rejected, also where 1/100 is not a whole number.
	load(t, writeBundle(t), Options{FirstTestTS: 10_000})
	checkRejected(t, writeBundle(t), Options{FirstTestTS: 10_001}, "not in milliseconds")
}

// TestLoadRejectsONNX covers bundles whose encoder does not reproduce the
// golden cases.
func TestLoadRejectsONNX(t *testing.T) {
	initORT(t)
	// Items 1 and 2 swapped in items.npy, with golden cases that match it;
	// the encoder's own table still has them in the original order.
	swapped := testVectors()
	swapped[2], swapped[3], swapped[4], swapped[5] = swapped[4], swapped[5], swapped[2], swapped[3]
	cases := map[string]struct {
		edit editFunc
		want string
	}{
		"golden vector": {func(f map[string][]byte, _ map[string]any) {
			f["golden.jsonl"] = editGolden(t, func(c map[string]any) { c["user_emb"].([]any)[1] = 0.5 })
		}, "user vector differs"},
		"items reordered": {func(f map[string][]byte, _ map[string]any) {
			f["items.npy"] = npy.Encode([]int{testItems + 1, 2}, swapped, nil)
			f["golden.jsonl"] = []byte(goldenLine(t, swapped, 50, []int32{1}))
		}, "user vector differs"},
		"other model": {withEncoder(t, "slow.onnx"), "Invalid input name: item_seq"},
		"zero output": {withEncoder(t, "zero.onnx"), "output is zero"},
		// Item 13 is past the encoder's table, and no golden case uses it.
		"unknown item": {func(f map[string][]byte, m map[string]any) {
			v := append(testVectors(), 0.5, 0.5)
			f["items.ids"] = append(f["items.ids"], "item13\n"...)
			f["items.npy"] = npy.Encode([]int{testItems + 2, 2}, v, nil)
			f["cooc_ids.npy"] = npy.Encode([]int{testItems + 2, CoocWidth}, nil, make([]int64, (testItems+2)*CoocWidth))
			f["cooc_counts.npy"] = npy.Encode([]int{testItems + 2, CoocWidth}, make([]float32, (testItems+2)*CoocWidth), nil)
			delete(f, "similar.npy")
			delete(f, "behind.npy")
			f["golden.jsonl"] = []byte(goldenLine(t, v, 50, []int32{1}))
			m["item_count"] = testItems + 1
		}, "items [1 13]"},
	}
	for name, tc := range cases {
		t.Run(name, func(t *testing.T) {
			checkRejected(t, writeBundle(t, withEncoder(t, "mean.onnx"), tc.edit), Options{}, tc.want)
		})
	}
}

// withRanker adds the named test model as the bundle's ranker, with the
// service's ranker_features and golden cases that carry the features of
// their candidates as tools/bundle computes them (ranker_golden.jsonl).
func withRanker(t testing.TB, model string) editFunc {
	data, golden := onnxtest.Model(t, model), onnxtest.Model(t, "ranker_golden.jsonl")
	return func(f map[string][]byte, m map[string]any) {
		f["ranker.onnx"], f["golden.jsonl"] = data, golden
		m["ranker_features"] = RankerFeatures
	}
}

// editCases applies edit to every golden case, decoded as JSON.
func editCases(t testing.TB, edit func(c map[string]any)) editFunc {
	return func(f map[string][]byte, _ map[string]any) {
		var out []byte
		for line := range bytes.Lines(f["golden.jsonl"]) {
			var c map[string]any
			if err := json.Unmarshal(line, &c); err != nil {
				t.Fatal(err)
			}
			edit(c)
			out = append(append(out, marshal(t, c)...), '\n')
		}
		f["golden.jsonl"] = out
	}
}

func TestLoadRanker(t *testing.T) {
	initORT(t)
	b, err := Load(writeBundle(t, withRanker(t, "linear_ranker.onnx")), Options{})
	if err != nil {
		t.Fatal(err)
	}
	if b.Ranker == nil || b.Ranker.Rows != RankerRows || b.Ranker.Features != len(RankerFeatures) {
		t.Fatalf("ranker %+v", b.Ranker)
	}
	x := []float32{1, 1, 1, 1, 1, 1}
	if _, err := b.Ranker.Rank(context.Background(), x); err != nil {
		t.Fatal(err)
	}
	if err := b.Close(); err != nil {
		t.Fatal(err)
	}
	if _, err := b.Ranker.Rank(context.Background(), x); !errors.Is(err, onnx.ErrClosed) {
		t.Fatalf("after Close: %v", err)
	}
}

// withOwn adds an own.npy that weighs an item's norm by 1 and ln(1 + its
// events) by 2, with a bias of -3, and what it gives the items of each
// golden case's history, worked out here.
func withOwn(t testing.TB) editFunc {
	return func(f map[string][]byte, _ map[string]any) {
		f["own.npy"] = npy.Encode([]int{8}, []float32{0, 0, 0, 1, 0, 0, 2, -3}, nil)
		editCases(t, func(c map[string]any) {
			events := map[int]float64{}
			for _, id := range c["history"].([]any) {
				events[int(id.(float64))]++
			}
			var scores []float64
			for _, id := range slices.Sorted(maps.Keys(events)) {
				x, y := testVectors()[2*id], testVectors()[2*id+1]
				scores = append(scores, math.Hypot(float64(x), float64(y))+2*math.Log1p(events[id])-3)
			}
			c["own_scores"] = scores
		})(f, nil)
	}
}

func TestLoadOwn(t *testing.T) {
	initORT(t)
	b := load(t, writeBundle(t, withRanker(t, "linear_ranker.onnx"), withOwn(t)), Options{})
	got := b.OwnHits([]int32{2, 5, 2}, []int32{2, 5, 2}, nil, nil, nil, nil)
	for i, id := range []int32{2, 5} {
		want := math.Hypot(float64(testVectors()[2*id]), float64(testVectors()[2*id+1])) + 2*math.Log(float64(3-i)) - 3
		if len(got) != 2 || got[i].ID != id || math.Abs(got[i].Score-want) > 1e-6 {
			t.Errorf("%v, want item %d with %g", got, id, want)
		}
	}

	ranked := withRanker(t, "linear_ranker.onnx")
	for name, tc := range map[string]struct {
		edits []editFunc
		want  string
	}{
		"without a ranker": {[]editFunc{withOwn(t), editCases(t, func(c map[string]any) { delete(c, "own_scores") })}, "own.npy listed without a ranker"},
		"another shape": {[]editFunc{ranked, withOwn(t), func(f map[string][]byte, _ map[string]any) {
			f["own.npy"] = npy.Encode([]int{9}, make([]float32, 9), nil)
		}}, "own.npy: shape [9], want [8] float32"},
		"not finite": {[]editFunc{ranked, withOwn(t), func(f map[string][]byte, _ map[string]any) {
			f["own.npy"] = npy.Encode([]int{8}, append(make([]float32, 7), float32(math.NaN())), nil)
		}}, "own.npy: non-finite value"},
		"scores without weights": {[]editFunc{ranked, withOwn(t), func(f map[string][]byte, _ map[string]any) { delete(f, "own.npy") }}, "own_scores without own.npy"},
		"weights without scores": {[]editFunc{ranked, withOwn(t), editCases(t, func(c map[string]any) { delete(c, "own_scores") })}, "own.npy needs own_scores"},
		"a score off": {[]editFunc{ranked, withOwn(t), editCases(t, func(c map[string]any) {
			c["own_scores"].([]any)[0] = c["own_scores"].([]any)[0].(float64) + 2e-4
		})}, "own_scores: item 1's differs by"},
	} {
		t.Run(name, func(t *testing.T) { checkRejected(t, writeBundle(t, tc.edits...), Options{}, tc.want) })
	}
}

// withAgain adds an again.npy, in which item i has -i / 4, to withOwn's
// bundle, with a weight of 3 before the bias, and what that adds to each
// golden case's own_scores.
func withAgain(t testing.TB) editFunc {
	return func(f map[string][]byte, m map[string]any) {
		withOwn(t)(f, m)
		m["ranker_features"] = append(slices.Clone(RankerFeatures), BoughtAgain)
		again := make([]float32, bundletest.Items+1)
		for i := range again {
			again[i] = -float32(i) / 4
		}
		f["again.npy"] = npy.Encode([]int{len(again)}, again, nil)
		f["own.npy"] = npy.Encode([]int{9}, []float32{0, 0, 0, 1, 0, 0, 2, 3, -3}, nil)
		editCases(t, func(c map[string]any) {
			ids := map[int]bool{}
			for _, id := range c["history"].([]any) {
				ids[int(id.(float64))] = true
			}
			for i, id := range slices.Sorted(maps.Keys(ids)) {
				c["own_scores"].([]any)[i] = c["own_scores"].([]any)[i].(float64) - 3*float64(id)/4
			}
		})(f, nil)
	}
}

// With again.npy an own item's score reads its value there too (D214); the
// bundles before it load and score as they did (TestLoadOwn).
func TestLoadAgain(t *testing.T) {
	initORT(t)
	ranked := withRanker(t, "linear_ranker.onnx")
	b := load(t, writeBundle(t, ranked, withAgain(t)), Options{})
	if !b.ReadsAgain || !slices.Equal(b.RankerFeatures, RankerFeatures) {
		t.Errorf("ranker_features %q, reads again.npy %v", b.RankerFeatures, b.ReadsAgain)
	}
	got := b.OwnHits([]int32{2, 5, 2}, []int32{2, 5, 2}, nil, nil, nil, nil)
	for i, id := range []int32{2, 5} {
		want := math.Hypot(float64(testVectors()[2*id]), float64(testVectors()[2*id+1])) + 2*math.Log(float64(3-i)) - 3*float64(id)/4 - 3
		if len(got) != 2 || got[i].ID != id || math.Abs(got[i].Score-want) > 1e-6 {
			t.Errorf("%v, want item %d with %g", got, id, want)
		}
	}

	again := func(edit func(v []float32) []float32) editFunc {
		return func(f map[string][]byte, _ map[string]any) {
			a, err := npy.Parse(f["again.npy"])
			if err != nil {
				t.Fatal(err)
			}
			v := edit(a.F32)
			f["again.npy"] = npy.Encode([]int{len(v)}, v, nil)
		}
	}
	const together = "again.npy, own.npy and bought_again in ranker_features come together or not at all"
	set := func(x float64) func([]float32) []float32 {
		return func(v []float32) []float32 { v[4] = float32(x); return v }
	}
	for name, tc := range map[string]struct {
		edits []editFunc
		want  string
	}{
		"another shape":   {[]editFunc{again(func(v []float32) []float32 { return v[1:] })}, "again.npy: shape [12], want float32 [13]"},
		"a share above 1": {[]editFunc{again(set(.1))}, "again.npy: item 4 has 0.1, no logarithm of a share"},
		"a share of 0":    {[]editFunc{again(set(math.Inf(-1)))}, "again.npy: item 4 has -Inf"},
		"not a number":    {[]editFunc{again(set(math.NaN()))}, "again.npy: item 4 has NaN"},
		"times": {[]editFunc{func(f map[string][]byte, _ map[string]any) {
			f["again.npy"] = npy.Encode([]int{13}, nil, make([]int64, 13))
		}}, "again.npy: shape [13], want float32 [13]"},
		"of the items beside": {[]editFunc{again(func(v []float32) []float32 { return append(v[1:], v[0]) })}, "own_scores: item 1's differs by"},
		"without its weight": {[]editFunc{func(f map[string][]byte, _ map[string]any) {
			f["own.npy"] = npy.Encode([]int{8}, make([]float32, 8), nil)
		}}, "own.npy: shape [8], want [9] float32"},
		"its weight alone": {[]editFunc{func(f map[string][]byte, _ map[string]any) { delete(f, "again.npy") }}, together},
		"without own.npy":  {[]editFunc{func(f map[string][]byte, _ map[string]any) { delete(f, "own.npy") }}, together},
		"without its name": {[]editFunc{func(_ map[string][]byte, m map[string]any) { m["ranker_features"] = RankerFeatures }}, "own.npy: shape [9], want [8] float32"},
		"its name alone": {[]editFunc{func(f map[string][]byte, m map[string]any) {
			withOwn(t)(f, m)
			delete(f, "again.npy")
		}}, "own.npy: shape [8], want [9] float32"},
		"without its name and weight": {[]editFunc{func(f map[string][]byte, m map[string]any) {
			withOwn(t)(f, m)
			m["ranker_features"] = RankerFeatures
		}}, together},
	} {
		t.Run(name, func(t *testing.T) {
			checkRejected(t, writeBundle(t, append([]editFunc{ranked, withAgain(t)}, tc.edits...)...), Options{}, tc.want)
		})
	}
}

func TestLoadRejectsRanker(t *testing.T) {
	initORT(t)
	features := func(v any) editFunc {
		return func(_ map[string][]byte, m map[string]any) { m["ranker_features"] = v }
	}
	reordered := append([]string{RankerFeatures[1], RankerFeatures[0]}, RankerFeatures[2:]...)
	cases := map[string]struct {
		edits []editFunc
		want  string
	}{
		"features missing":   {[]editFunc{withRanker(t, "linear_ranker.onnx"), features(nil)}, "ranker_features"},
		"features reordered": {[]editFunc{withRanker(t, "linear_ranker.onnx"), features(reordered)}, "ranker_features"},
		"feature extra":      {[]editFunc{withRanker(t, "linear_ranker.onnx"), features(append(RankerFeatures[:6:6], "item_norm"))}, "ranker_features"},
		"built before cooc_count": {[]editFunc{withRanker(t, "linear_ranker.onnx"), features([]string{"vector_score", "cooc_score", "popular_score", "item_norm", "last_item_cosine", "log_history_len"})},
			"built by recserve 0.4.0 or before: build it again from the same export with the recserve-bundle image"},
		"built by a later release": {[]editFunc{withRanker(t, "linear_ranker.onnx"), features(append(RankerFeatures[:6:6], "x"))},
			"learned on x, which this gateway does not know, so it was built by a later release: start the gateway image of that release"},
		"features alone":           {[]editFunc{features(RankerFeatures)}, "ranker_features without ranker.onnx"},
		"rows mixed":               {[]editFunc{withRanker(t, "cross_row_ranker.onnx")}, "changes with rows [0]"},
		"next row added":           {[]editFunc{withRanker(t, "next_row_ranker.onnx")}, "changes with rows [1 256 511]"},
		"the number of rows added": {[]editFunc{withRanker(t, "count_ranker.onnx")}, "the score of row 0 changes by 256 with half the rows"},
		// Python's features of a case, and the service's, may differ by
		// rounding only.
		"feature off": {[]editFunc{withRanker(t, "linear_ranker.onnx"), editCases(t, func(c map[string]any) {
			row := c["features"].([]any)[1].([]any)
			row[5] = row[5].(float64) + 2e-6
		})}, "feature log_history_len of candidate 7 differs by"},
		"no features": {[]editFunc{withRanker(t, "linear_ranker.onnx"), editCases(t, func(c map[string]any) {
			delete(c, "features")
		})}, "needs candidates and their features"},
		"features without a ranker": {[]editFunc{withRanker(t, "linear_ranker.onnx"), func(f map[string][]byte, m map[string]any) {
			delete(f, "ranker.onnx")
			delete(m, "ranker_features")
		}}, "candidates without a ranker"},
		"column output": {[]editFunc{withRanker(t, "column_ranker.onnx")}, "Invalid rank for output: score"},
		"other model":   {[]editFunc{withRanker(t, "mean.onnx")}, "Invalid input name: features"},
	}
	for name, tc := range cases {
		t.Run(name, func(t *testing.T) {
			checkRejected(t, writeBundle(t, tc.edits...), Options{}, tc.want)
		})
	}
}

// withStreamRanker adds a stream window of 7 days and the test ranker over
// the eleven features, with golden cases that carry their stream inputs
// (stream_golden.jsonl): the stream state they come from differs from the
// bundle's co-occurrence table and popularity list. As build.py does, it
// adds each item's first event time in the events before the cases, where
// the bundle's data ends (first_ts.npy).
func withStreamRanker(t testing.TB) editFunc {
	data, golden := onnxtest.Model(t, "stream_ranker.onnx"), onnxtest.Model(t, "stream_golden.jsonl")
	return func(f map[string][]byte, m map[string]any) {
		f["ranker.onnx"], f["golden.jsonl"] = data, golden
		f["first_ts.npy"] = npy.Encode([]int{bundletest.Items + 1}, nil, onnxtest.StreamFirstTS())
		m["ranker_features"] = slices.Concat(RankerFeatures, RecencyFeatures)
		m["stream"] = map[string]any{"popular_window_ms": 7 * day}
		m["train_cutoff_ts"] = onnxtest.StreamTS - 1
	}
}

// withFirstTS makes first the bundle's first_ts.npy.
func withFirstTS(first []int64) editFunc {
	return func(f map[string][]byte, _ map[string]any) {
		f["first_ts.npy"] = npy.Encode([]int{len(first)}, nil, first)
	}
}

// sixFeatures makes stream_golden.jsonl's cases those of a ranker over the
// six features, without the recency columns or first_ts.npy.
func sixFeatures(t testing.TB) editFunc {
	data := onnxtest.Model(t, "linear_ranker.onnx")
	cases := editCases(t, func(c map[string]any) {
		rows := c["features"].([]any)
		for i, row := range rows {
			rows[i] = row.([]any)[:6]
		}
	})
	return func(f map[string][]byte, m map[string]any) {
		cases(f, m)
		f["ranker.onnx"], m["ranker_features"] = data, RankerFeatures
		delete(f, "first_ts.npy")
	}
}

// A bundle with a stream window loads with a ranker over the eleven
// features or the six, its golden features computed from the stream inputs
// of each case; over the eleven also without first_ts.npy, as built before
// it (D081, amended).
func TestLoadStreamRanker(t *testing.T) {
	initORT(t)
	for name, edits := range map[string][]editFunc{
		"eleven":                  {withStreamRanker(t)},
		"eleven without first_ts": {withStreamRanker(t), func(f map[string][]byte, _ map[string]any) { delete(f, "first_ts.npy") }},
		"six":                     {withStreamRanker(t), sixFeatures(t)},
	} {
		t.Run(name, func(t *testing.T) {
			b, err := Load(writeBundle(t, edits...), Options{})
			if err != nil {
				t.Fatal(err)
			}
			defer b.Close() //nolint:errcheck // a test bundle
			if b.Stream == nil || b.Stream.PopularWindowMS != 7*day || b.Ranker.Features != len(b.RankerFeatures) {
				t.Errorf("stream %+v, ranker of %d features for %q", b.Stream, b.Ranker.Features, b.RankerFeatures)
			}
			if want := name == "eleven"; (b.FirstTS != nil) != want || want && !slices.Equal(b.FirstTS, onnxtest.StreamFirstTS()) {
				t.Errorf("first event times %v", b.FirstTS)
			}
		})
	}
}

// The rows of the golden cases take part in the ranker's check against ONNX
// Runtime (D210), which a closed one refuses.
func TestGoldenRowsConfirmRanker(t *testing.T) {
	initORT(t)
	b, err := Load(writeBundle(t, withStreamRanker(t)), Options{})
	if err != nil {
		t.Fatal(err)
	}
	defer b.Close() //nolint:errcheck // a test bundle
	if err := b.Ranker.Close(); err != nil {
		t.Fatal(err)
	}
	if err := b.checkGolden(onnxtest.Model(t, "stream_golden.jsonl")); !errors.Is(err, onnx.ErrClosed) {
		t.Errorf("the golden cases with a closed ranker: %v", err)
	}
}

func TestLoadRejectsStream(t *testing.T) {
	initORT(t)
	stream := func(v any) editFunc {
		return func(_ map[string][]byte, m map[string]any) { m["stream"] = v }
	}
	cases := map[string]struct {
		edits []editFunc
		want  string
	}{
		"recency without a window": {[]editFunc{withStreamRanker(t), stream(nil)}, "ranker_features"},
		"no window":                {[]editFunc{withStreamRanker(t), stream(map[string]any{"popular_window_ms": 0})}, "popular_window_ms 0"},
		"no ts": {[]editFunc{withStreamRanker(t), editCases(t, func(c map[string]any) { delete(c, "ts") })},
			"needs ts, 1 cooc_rows, as many cooc_counts and popular"},
		"no counts": {[]editFunc{withStreamRanker(t), editCases(t, func(c map[string]any) { delete(c, "cooc_counts") })},
			"needs ts, 1 cooc_rows, as many cooc_counts and popular"},
		"a count short": {[]editFunc{withStreamRanker(t), editCases(t, func(c map[string]any) {
			rows := c["cooc_counts"].([]any)
			rows[len(rows)-1] = rows[len(rows)-1].([]any)[1:] // of both cases, the row that is not empty
		})}, "cooc_rows and cooc_counts of seed 0 have"},
		"count off": {[]editFunc{withStreamRanker(t), editCases(t, func(c map[string]any) {
			rows := c["cooc_counts"].([]any)
			rows[len(rows)-1].([]any)[1] = 9 // of item 2, the first candidate
		})}, "feature cooc_count of candidate"},
		"window count off": {[]editFunc{withStreamRanker(t), editCases(t, func(c map[string]any) {
			c["window_counts"].([]any)[0] = 2
		})}, "feature window_count of candidate 2 differs"},
		"recent count off": {[]editFunc{withStreamRanker(t), editCases(t, func(c map[string]any) {
			c["recent_counts"].([]any)[0] = 2
		})}, "feature recent_count of candidate 2 differs"},
		"no recent_counts": {[]editFunc{withStreamRanker(t), editCases(t, func(c map[string]any) {
			delete(c, "recent_counts")
		})}, "needs window_counts, recent_counts and first_ts for each candidate"},
		"no first_ts": {[]editFunc{withStreamRanker(t), sixFeatures(t), editCases(t, func(c map[string]any) {
			delete(c, "first_ts")
		})}, "needs window_counts, recent_counts and first_ts for each candidate"},
		"first_ts.npy without item_age": {[]editFunc{withStreamRanker(t), sixFeatures(t), withFirstTS(onnxtest.StreamFirstTS())},
			"first_ts.npy listed for a ranker without item_age"},
		"first_ts.npy of another shape": {[]editFunc{withStreamRanker(t), withFirstTS(onnxtest.StreamFirstTS()[1:])},
			"first_ts.npy: shape [12], want int64 [13]"},
		"first_ts.npy after the cutoff": {[]editFunc{withStreamRanker(t), withFirstTS(append(onnxtest.StreamFirstTS()[:12], onnxtest.StreamTS))},
			"item 12's first event, 864000000, is after train_cutoff_ts 863999999"},
		// Item 1's first event a millisecond earlier than the golden cases'.
		"first_ts.npy not the cases'": {[]editFunc{withStreamRanker(t), withFirstTS(append([]int64{math.MaxInt64, day - 1}, onnxtest.StreamFirstTS()[2:]...))},
			"item 1's first event is 86399999 in first_ts.npy, 86400000 in the trainer's state"},
		"stream inputs without a window": {[]editFunc{withRanker(t, "linear_ranker.onnx"), editCases(t, func(c map[string]any) {
			c["ts"] = 1
		})}, "stream inputs without a stream window"},
		// The bundle's own tables in place of the stream inputs.
		"stream inputs replaced": {[]editFunc{withStreamRanker(t), editCases(t, func(c map[string]any) {
			c["popular"] = []any{3, 1}
		})}, "feature popular_score of candidate"},
	}
	for name, tc := range cases {
		t.Run(name, func(t *testing.T) {
			checkRejected(t, writeBundle(t, tc.edits...), Options{}, tc.want)
		})
	}
}

// item_age in hours, not days, fails the golden cases: an item with an
// event before the cases' time has an age that the unit changes.
func TestLoadRejectsItemAgeInHours(t *testing.T) {
	initORT(t)
	defer func(u float64) { ageUnit = u }(ageUnit)
	ageUnit = float64(time.Hour / time.Millisecond)
	checkRejected(t, writeBundle(t, withStreamRanker(t)), Options{}, "feature item_age of candidate 2 differs")
}

const day = 86_400_000

// The stream state in Go, given the events the golden cases' stream state
// was given in Python, gives the same inputs; without one of the events,
// it does not.
func TestCheckStreamGolden(t *testing.T) {
	initORT(t)
	b, err := Load(writeBundle(t, withStreamRanker(t)), Options{})
	if err != nil {
		t.Fatal(err)
	}
	defer b.Close() //nolint:errcheck // a test bundle
	state := func(rows []dataset.Row) *fresh.State {
		h := history.NewMemory(0)
		var evs []history.Event
		for _, r := range rows {
			evs = append(evs, history.Event{ID: history.EventID(r.User, r.Item, r.TS), User: r.User, Item: r.Item, TS: r.TS})
		}
		if err := h.Append(context.Background(), evs); err != nil {
			t.Fatal(err)
		}
		fe, err := fresh.Events(context.Background(), h, b.Lookup, rows)
		if err != nil {
			t.Fatal(err)
		}
		s := fresh.New(b.ItemCount)
		s.Add(fe...)
		return s
	}
	if err := b.CheckStreamGolden(state(onnxtest.StreamEvents)); err != nil {
		t.Fatal(err)
	}
	for i := range onnxtest.StreamEvents[:len(onnxtest.StreamEvents)-1] { // the last is at the cases' time
		if err := b.CheckStreamGolden(state(slices.Delete(slices.Clone(onnxtest.StreamEvents), i, i+1))); err == nil {
			t.Errorf("without event %d: no error", i)
		}
	}
}

func checkRejected(t *testing.T, dir string, opt Options, want string) {
	t.Helper()
	b, err := Load(dir, opt)
	if err == nil {
		t.Errorf("accepted; want an error with %q", want)
		if err := b.Close(); err != nil {
			t.Error(err)
		}
		return
	}
	if !strings.Contains(err.Error(), want) {
		t.Fatalf("err = %v, want %q", err, want)
	}
	t.Logf("rejected: %v", err)
}

// editGolden returns the golden file of history [1], changed by edit.
func editGolden(t testing.TB, edit func(map[string]any)) []byte {
	t.Helper()
	var c map[string]any
	if err := json.Unmarshal([]byte(goldenLine(t, testVectors(), 50, []int32{1})), &c); err != nil {
		t.Fatal(err)
	}
	edit(c)
	return append(marshal(t, c), '\n')
}

// TestLoadHistoryRaw checks a golden case's raw history against items.ids.
// Without it a bundle whose items.ids has two lines swapped loads, since
// every other golden field holds internal IDs.
func TestLoadHistoryRaw(t *testing.T) {
	withRaw := func(raw ...any) editFunc {
		return func(f map[string][]byte, _ map[string]any) {
			var c map[string]any
			if err := json.Unmarshal([]byte(goldenLine(t, testVectors(), 50, []int32{1, 4})), &c); err != nil {
				t.Fatal(err)
			}
			if raw != nil {
				c["history_raw"] = raw
			}
			f["golden.jsonl"] = append(marshal(t, c), '\n')
		}
	}
	swap := func(f map[string][]byte, _ map[string]any) {
		f["items.ids"] = []byte(strings.Replace(string(f["items.ids"]), "item1\nitem2\n", "item2\nitem1\n", 1))
	}
	load(t, writeBundle(t, withRaw("item1", "item4")), Options{})
	load(t, writeBundle(t, withRaw(), swap), Options{})
	checkRejected(t, writeBundle(t, withRaw("item1", "item4"), swap), Options{}, "history_raw \"item1\" is internal ID 2")
	checkRejected(t, writeBundle(t, withRaw("item1")), Options{}, "history_raw has 1 items")
	checkRejected(t, writeBundle(t, withRaw("item1", "nosuch")), Options{}, "history_raw \"nosuch\" is not in items.ids")
	empty := func(f map[string][]byte, m map[string]any) {
		withRaw()(f, m)
		var c map[string]any
		if err := json.Unmarshal(f["golden.jsonl"], &c); err != nil {
			t.Fatal(err)
		}
		c["history_raw"] = []any{}
		f["golden.jsonl"] = append(marshal(t, c), '\n')
	}
	checkRejected(t, writeBundle(t, empty), Options{}, "history_raw has 0 items")
}

func TestLoadRejectsTamperedFile(t *testing.T) {
	dir := writeBundle(t)
	if err := os.WriteFile(filepath.Join(dir, "items.ids"), []byte("tampered\n"), 0o644); err != nil {
		t.Fatal(err)
	}
	if _, err := Load(dir, Options{}); err == nil || !strings.Contains(err.Error(), "checksum") {
		t.Fatalf("err = %v", err)
	}
}

// A bundle's version is derived from its files as tools/bundle/build.py
// derives it; the expected value was computed with that formula in Python.
func TestVersionOf(t *testing.T) {
	if got := VersionOf(map[string]string{"items.npy": "ab", "golden.jsonl": "cd", "items.ids": "ef"}); got != "2e07d71d1077" {
		t.Fatalf("VersionOf = %q", got)
	}
}

// Load and Vectors reject a bundle whose model_version is not the one its
// files give, as when a bundle is put in the place of another under its name
// (D046).
func TestLoadRejectsVersion(t *testing.T) {
	dir := writeBundle(t, bundletest.Version("v2"))
	checkRejected(t, dir, Options{}, "model_version")
	if _, _, err := Vectors(dir); err == nil || !strings.Contains(err.Error(), "model_version") {
		t.Fatalf("Vectors: err = %v", err)
	}
}

// Vectors returns the manifest and the vectors Load does, from a bundle
// whose other files it does not read, and rejects a changed items.npy.
func TestVectors(t *testing.T) {
	dir := writeBundle(t)
	want := load(t, dir, Options{})
	if err := os.WriteFile(filepath.Join(dir, "golden.jsonl"), []byte("tampered\n"), 0o644); err != nil {
		t.Fatal(err)
	}
	m, rows, err := Vectors(dir)
	if err != nil {
		t.Fatal(err)
	}
	if m.ModelVersion != want.ModelVersion || rows.Dim != want.Dim || !slices.Equal(rows.Data, want.Vectors.Data) {
		t.Fatalf("version %q, dim %d, %d values", m.ModelVersion, rows.Dim, len(rows.Data))
	}
	data, err := os.ReadFile(filepath.Join(dir, "items.npy"))
	if err != nil {
		t.Fatal(err)
	}
	data[len(data)-1] ^= 1
	if err := os.WriteFile(filepath.Join(dir, "items.npy"), data, 0o644); err != nil {
		t.Fatal(err)
	}
	if _, _, err := Vectors(dir); err == nil || !strings.Contains(err.Error(), "checksum") {
		t.Fatalf("err = %v", err)
	}
	if _, _, err := Vectors(t.TempDir()); err == nil {
		t.Fatal("an empty directory was accepted")
	}
}

// TestRealBundle loads the bundle built by tools/bundle when RECSERVE_BUNDLE
// names its directory; a bundle with an ONNX user encoder also needs
// RECSERVE_ORT_LIB. The bundle must have been built on this machine: the
// user vectors computed here must match its golden ones within 1e-5, the
// bound for the same machine, tighter than the 1e-4 Load accepts.
func TestRealBundle(t *testing.T) {
	dir := os.Getenv("RECSERVE_BUNDLE")
	if dir == "" {
		t.Skip("RECSERVE_BUNDLE not set")
	}
	if lib := os.Getenv("RECSERVE_ORT_LIB"); lib != "" {
		if err := onnx.Init(lib); err != nil {
			t.Fatal(err)
		}
	}
	b := load(t, dir, Options{})
	golden, err := os.ReadFile(filepath.Join(dir, "golden.jsonl"))
	if err != nil {
		t.Fatal(err)
	}
	var worst float64
	sc := bufio.NewScanner(bytes.NewReader(golden))
	sc.Buffer(nil, 1<<20)
	for sc.Scan() {
		var c goldenCase
		if err := json.Unmarshal(sc.Bytes(), &c); err != nil {
			t.Fatal(err)
		}
		uv, err := b.UserVector(context.Background(), c.History)
		if err != nil {
			t.Fatal(err)
		}
		for j, v := range uv {
			worst = max(worst, math.Abs(float64(v-c.UserEmb[j])))
		}
	}
	if err := sc.Err(); err != nil {
		t.Fatal(err)
	}
	t.Logf("%s: %d items, dim %d, user encoder %s, largest difference from the golden user vectors %g",
		b.ModelVersion, b.ItemCount, b.Dim, b.UserEncoder, worst)
	if worst > 1e-5 {
		t.Fatalf("user vectors differ from the golden ones by %g", worst)
	}
}

// BenchmarkOwnHits is what the own items of the longest history take, 500
// events on as many items, without again.npy and with it.
func BenchmarkOwnHits(b *testing.B) {
	const items, dim = 1000, 64
	r := rand.New(rand.NewPCG(1, 1))
	data := make([]float32, (items+1)*dim)
	for i := dim; i < len(data); i++ {
		data[i] = r.Float32()
	}
	rows, err := vec.NewMatrix(dim, data)
	if err != nil {
		b.Fatal(err)
	}
	hist, uv := make([]int32, 500), data[dim:2*dim]
	for i := range hist {
		hist[i] = int32(2*i + 1)
	}
	names := slices.Concat(RankerFeatures, RecencyFeatures)
	rec := &Recency{TS: 1e12, Row: func(int32) []vec.Hit { return nil }, Count: func(id int32) int { return int(id) }, Recent: func(id int32) int { return int(id) },
		First: func(int32) (int64, bool) { return 1e11, true }}
	for _, again := range []bool{false, true} {
		b.Run(fmt.Sprint("again=", again), func(b *testing.B) {
			bn := New(Manifest{ItemCount: items, Dim: dim, RankerFeatures: names}, make([]string, items+1), rows, nil, nil, nil)
			bn.Own = make([]float32, len(names)+2)
			if again {
				bn.Own, bn.Again = make([]float32, len(names)+3), make([]float32, items+1)
			}
			for b.Loop() {
				bn.OwnHits(hist, hist, uv, nil, nil, rec)
			}
		})
	}
}

// categories.json gives each category its items, those most bought first, and
// a file that names an item twice or one the bundle lacks is refused.
func TestLoadCategories(t *testing.T) {
	with := func(json string) editFunc {
		return func(f map[string][]byte, _ map[string]any) { f["categories.json"] = []byte(json) }
	}
	b := load(t, writeBundle(t, with(`{"Toys": [5, 12, 1], "Toys > Balls": []}`)), Options{})
	toys, balls := b.Categories["Toys"], b.Categories["Toys > Balls"]
	if len(b.Categories) != 2 || !slices.Equal(toys.Best, []int32{5, 12, 1}) || balls == nil || balls.Has(5) {
		t.Errorf("categories %v", b.Categories)
	}
	for id := range int32(testItems + 2) {
		if toys.Has(id) != slices.Contains([]int32{1, 5, 12}, id) {
			t.Errorf("Toys has item %d: %v", id, toys.Has(id))
		}
	}
	for name, json := range map[string]string{"twice": `{"Toys": [5, 1, 5]}`, "padding": `{"Toys": [0]}`, "beyond": `{"Toys": [13]}`, "names": `{"Toys": ["a"]}`} {
		t.Run(name, func(t *testing.T) { checkRejected(t, writeBundle(t, with(json)), Options{}, "categories.json: ") })
	}
}
