package bundle

import (
	"bytes"
	"context"
	"encoding/binary"
	"fmt"
	"math"
	"math/rand/v2"
	"slices"
	"testing"

	"github.com/sHyanorn/recserve/internal/npy"
	"github.com/sHyanorn/recserve/internal/onnx/onnxtest"
	"github.com/sHyanorn/recserve/internal/vec"
)

// withPartners makes the bundle testdata.py's with a table of partners: three
// customers and four of the items, and a request 240 days after a line and
// 120 days after another (partner_golden.jsonl).
func withPartners(t testing.TB) editFunc {
	ranker, golden, table := onnxtest.Model(t, "partner_ranker.onnx"), onnxtest.Model(t, "partner_golden.jsonl"), onnxtest.Model(t, "partners.npy")
	return func(f map[string][]byte, m map[string]any) {
		f["ranker.onnx"], f["golden.jsonl"], f["partners.npy"] = ranker, golden, table
		m["ranker_features"] = slices.Concat(RankerFeatures, RecencyFeatures, []string{PartnerSum})
		m["stream"] = map[string]any{"popular_window_ms": 7 * day}
		m["train_cutoff_ts"] = 400*day - 1
	}
}

// The case that testdata.py gives and a person can recompute: customer a bought
// item 1 240 days before the request and item 2 120 days before it, which count
// 1/4 and 1/2, and item 3 weighs (ln 3)² beside item 1 and (ln 4)² beside item
// 2. Item 4 weighs as much beside item 1, whose row has no place left for it.
func TestLoadPartners(t *testing.T) {
	initORT(t)
	b := load(t, writeBundle(t, withPartners(t)), Options{})
	one, two := math.Pow(math.Log(3), 2), math.Pow(math.Log(4), 2)
	if len(b.Partners) != 13*2 || b.Partners[1*2+1].ID != 3 || b.Partners[2*2+1].ID != 3 || math.Abs(float64(b.Partners[2*2+1].Weight)-two) > 1e-6 {
		t.Fatalf("partners %v", b.Partners)
	}
	sums := b.partnerSums([]int32{3, 4}, []int32{1, 2}, []int64{160 * day, 280 * day}, 400*day)
	if want := one/4 + two/2; math.Abs(sums[3]-want) > 1e-6 || sums[4] != 0 || len(sums) != 2 {
		t.Errorf("sums %v, want %g for item 3 and 0 for item 4", sums, want)
	}
	if b.Ranker.Features != 12 || !b.Recency() {
		t.Errorf("a ranker of %d features, recency %v", b.Ranker.Features, b.Recency())
	}
}

func TestLoadRejectsPartners(t *testing.T) {
	initORT(t)
	header := bytes.IndexByte(onnxtest.Model(t, "partners.npy"), '\n') + 1
	// data changes the table's pairs, 8 bytes each and two to a row.
	data := func(edit func(d []byte) []byte) editFunc {
		return func(f map[string][]byte, _ map[string]any) {
			f["partners.npy"] = slices.Concat(f["partners.npy"][:header], edit(slices.Clone(f["partners.npy"][header:])))
		}
	}
	shape := func(from, to string) editFunc {
		return func(f map[string][]byte, _ map[string]any) {
			f["partners.npy"] = bytes.Replace(f["partners.npy"], []byte(from), []byte(to), 1)
		}
	}
	weight := func(w float32) editFunc {
		return data(func(d []byte) []byte {
			binary.LittleEndian.PutUint32(d[2*16+4:], math.Float32bits(w))
			return d
		})
	}
	const together = "partners.npy and partner_sum in ranker_features come together or not at all"
	const times = "partners.npy needs history_ts, a time for each entry of the history, and those need partners.npy"
	names := func(names ...string) editFunc {
		return func(_ map[string][]byte, m map[string]any) {
			m["ranker_features"] = slices.Concat(RankerFeatures, RecencyFeatures, names)
		}
	}
	for name, tc := range map[string]struct {
		edits []editFunc
		want  string
	}{
		"each row that of the item before": {[]editFunc{data(func(d []byte) []byte { return append(d[len(d)-16:], d[:len(d)-16]...) })}, "feature partner_sum of candidate 3 differs by"},
		"cut short":                        {[]editFunc{data(func(d []byte) []byte { return d[:len(d)-4] })}, "partners.npy: 204 data bytes for 26 pairs"},
		"a row short":                      {[]editFunc{shape("(13, 2)", "(12, 2)"), data(func(d []byte) []byte { return d[16:] })}, "partners.npy: shape [12 2], want 13 rows of pairs"},
		"of one dimension":                 {[]editFunc{shape("(13, 2)", "(26,)  ")}, "partners.npy: shape [26], want 13 rows of pairs"},
		"without a place":                  {[]editFunc{shape("(13, 2)", "(13, 0)"), data(func([]byte) []byte { return nil })}, "partners.npy: shape [13 0], want 13 rows of pairs"},
		"numbers alone": {[]editFunc{func(f map[string][]byte, _ map[string]any) {
			f["partners.npy"] = npy.Encode([]int{13, 2}, make([]float32, 26), nil)
		}}, "partners.npy: shape [13 2], want 13 rows of pairs"},
		"not a number":        {[]editFunc{weight(float32(math.NaN()))}, "partners.npy: weight NaN"},
		"infinite":            {[]editFunc{weight(float32(math.Inf(1)))}, "partners.npy: weight +Inf"},
		"below 0":             {[]editFunc{weight(-1)}, "partners.npy: weight -1"},
		"an unknown item":     {[]editFunc{data(func(d []byte) []byte { d[2*16] = 13; return d })}, "partners.npy: ID 13 out of range"},
		"without its name":    {[]editFunc{names()}, together},
		"its name alone":      {[]editFunc{func(f map[string][]byte, _ map[string]any) { delete(f, "partners.npy") }}, together},
		"beside another name": {[]editFunc{names(PartnerSum, "x")}, "its ranker learned on x, which this gateway does not know, so it was built by a later release"},
		"weighed for own items too": {[]editFunc{func(f map[string][]byte, _ map[string]any) {
			f["own.npy"] = npy.Encode([]int{14}, make([]float32, 14), nil)
		}}, "own.npy: shape [14], want [13] float32"},
		"without the times":     {[]editFunc{editCases(t, func(c map[string]any) { delete(c, "history_ts") })}, times},
		"a time short":          {[]editFunc{editCases(t, func(c map[string]any) { c["history_ts"] = c["history_ts"].([]any)[1:] })}, times},
		"times of other lines":  {[]editFunc{editCases(t, func(c map[string]any) { slices.Reverse(c["history_ts"].([]any)) })}, "feature partner_sum of candidate 3 differs by"},
		"times without a table": {[]editFunc{withStreamRanker(t), func(f map[string][]byte, _ map[string]any) { delete(f, "partners.npy") }, editCases(t, func(c map[string]any) { c["history_ts"] = []any{1} })}, times},
	} {
		t.Run(name, func(t *testing.T) {
			checkRejected(t, writeBundle(t, append([]editFunc{withPartners(t)}, tc.edits...)...), Options{}, tc.want)
		})
	}
}

// pairsOf returns a bundle of items with random rows of so many partners, some
// of them empty places.
func pairsOf(r *rand.Rand, items, width int) *Bundle {
	b := &Bundle{Manifest: Manifest{ItemCount: items}, Partners: make([]npy.Pair, (items+1)*width)}
	for at := width; at < len(b.Partners); at++ {
		if at%width < width-at/width%3 {
			b.Partners[at] = npy.Pair{ID: int32(1 + r.IntN(items)), Weight: r.Float32() * 100}
		}
	}
	return b
}

// An entry counts half for every 120 days between it and the request, in full
// at the request's time, after it and where its time is not known, and as often
// as it stands in the history; the empty places of a row count for nobody.
func TestPartnerSumsAreAPlainLoop(t *testing.T) {
	r := rand.New(rand.NewPCG(3, 4))
	const items, width, ts = 30, 5, 1000 * day
	b := pairsOf(r, items, width)
	ids := make([]int32, items)
	for i := range ids {
		ids[i] = int32(i + 1)
	}
	for n := range 60 {
		hist, times := make([]int32, r.IntN(40)), []int64(nil)
		for i := range hist {
			hist[i] = int32(1 + r.IntN(items))
			if n%3 > 0 {
				times = append(times, ts+int64(r.IntN(500*day))-400*day)
			}
		}
		got := b.partnerSums(ids, hist, times, ts)
		for _, id := range ids {
			var want float64
			for i, line := range hist {
				for _, p := range b.Partners[int(line)*width : (int(line)+1)*width] {
					if p.ID == id && (times == nil || times[i] >= ts) {
						want += float64(p.Weight)
					} else if p.ID == id {
						want += float64(p.Weight) * math.Pow(.5, float64(ts-times[i])/day/120)
					}
				}
			}
			if math.Abs(got[id]-want) > 1e-9*(1+want) {
				t.Fatalf("item %d: %v, want %v", id, got[id], want)
			}
		}
		if len(got) != items {
			t.Fatalf("sums for %d items, want %d", len(got), items)
		}
	}
}

// BenchmarkPartnerSums times the sums for the 512 candidates of a request with
// the median history of a supermarket's customers, 60 lines, and with the
// longest that a gateway reads. Each request has other items, so that the caches
// do not hold its rows.
func BenchmarkPartnerSums(b *testing.B) {
	for _, items := range []int{25_612, 1_000_000} {
		for _, width := range []int{5, 10} {
			r := rand.New(rand.NewPCG(1, 2))
			bn := pairsOf(r, items, width)
			some := func(n int) []int32 {
				out := make([]int32, n)
				for i := range out {
					out[i] = int32(1 + r.IntN(items))
				}
				return out
			}
			for _, lines := range []int{60, 500} {
				hists, times, ids := make([][]int32, 200), make([]int64, lines), make([][]int32, 200)
				for q := range hists {
					hists[q], ids[q] = some(lines), some(RankerRows)
				}
				b.Run(fmt.Sprintf("%d-items/%d-partners/%d-lines", items, width, lines), func(b *testing.B) {
					b.ReportAllocs()
					for q := 0; b.Loop(); q++ {
						bn.partnerSums(ids[q%200], hists[q%200], times, 300*day)
					}
				})
			}
		}
	}
}

// The ranker's column is the last one.
func TestPartnerSumIsTheLastColumn(t *testing.T) {
	initORT(t)
	b := load(t, writeBundle(t, withPartners(t)), Options{})
	rec := &Recency{TS: 400 * day, Times: []int64{160 * day, 280 * day}, Row: func(int32) []vec.Hit { return nil },
		Count: func(int32) int { return 0 }, Recent: func(int32) int { return 0 }, First: func(int32) (int64, bool) { return 0, false }}
	uv, err := b.UserVector(context.Background(), []int32{1, 2})
	if err != nil {
		t.Fatal(err)
	}
	x := b.Features([]int32{3, 1}, []int32{1, 2}, uv, nil, nil, rec)
	// Item 1 has nothing from its own line and (ln 4)² from item 2's.
	if want := math.Log1p(math.Pow(math.Log(4), 2) / 2); len(x) != 24 || math.Abs(float64(x[11])-.816534) > 1e-6 || math.Abs(float64(x[23])-want) > 1e-6 {
		t.Errorf("rows %v, want .816534 and %g as the last of each", x, want)
	}
}
