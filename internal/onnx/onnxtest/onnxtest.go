// Package onnxtest gives tests the ONNX Runtime library and the test models
// in testdata, written by tools/bundle/testdata.py.
package onnxtest

import (
	"bufio"
	"bytes"
	"crypto/sha256"
	"embed"
	"encoding/hex"
	"math"
	"os"
	"slices"
	"strconv"
	"strings"
	"testing"

	"google.golang.org/protobuf/encoding/protowire"

	"github.com/sHyanorn/recserve/internal/dataset"
)

//go:embed testdata
var testdata embed.FS

// Lib returns the ONNX Runtime library named by RECSERVE_ORT_LIB. Without
// it the test is skipped, or fails if RECSERVE_REQUIRE_ORT is set, as in CI.
func Lib(t testing.TB) string {
	t.Helper()
	lib := os.Getenv("RECSERVE_ORT_LIB")
	if lib == "" {
		if os.Getenv("RECSERVE_REQUIRE_ORT") != "" {
			t.Fatal("RECSERVE_REQUIRE_ORT is set but RECSERVE_ORT_LIB is not")
		}
		t.Skip("RECSERVE_ORT_LIB not set")
	}
	return lib
}

// Model returns the named model from testdata after checking it against
// testdata/SHA256SUMS.
func Model(t testing.TB, name string) []byte {
	t.Helper()
	sums, err := testdata.ReadFile("testdata/SHA256SUMS")
	if err != nil {
		t.Fatal(err)
	}
	data, err := testdata.ReadFile("testdata/" + name)
	if err != nil {
		t.Fatal(err)
	}
	sum := sha256.Sum256(data)
	got := hex.EncodeToString(sum[:])
	sc := bufio.NewScanner(bytes.NewReader(sums))
	for sc.Scan() {
		if want, file, ok := strings.Cut(sc.Text(), "  "); ok && file == name {
			if got != want {
				t.Fatalf("testdata/%s: sha256 %s, SHA256SUMS says %s", name, got, want)
			}
			return data
		}
	}
	t.Fatalf("testdata/%s is not in SHA256SUMS", name)
	return nil
}

// WithIdleNode returns a model whose input is features with a node more, which
// copies the input for nobody: the scores stay, and the model is none that
// onnx runs without ONNX Runtime. In protobuf, a message appended to
// another one is merged into it.
func WithIdleNode(model []byte) []byte {
	field := func(num protowire.Number, b []byte) []byte {
		return protowire.AppendBytes(protowire.AppendTag(nil, num, protowire.BytesType), b)
	}
	node := slices.Concat(field(1, []byte("features")), field(2, []byte("idle")), field(4, []byte("Identity")))
	return slices.Concat(model, field(7, field(1, node)))
}

// MeanItems and MeanDim are the shape of the item table of mean.onnx.
const MeanItems, MeanDim = 12, 2

// MeanVectors returns the item table of mean.onnx, row by row: row i, for i
// from 1 to MeanItems, is (cos i, sin i) / i; row 0 is padding and zero.
func MeanVectors() []float32 {
	v := make([]float32, MeanDim*(MeanItems+1))
	for i := 1; i <= MeanItems; i++ {
		v[2*i] = float32(math.Cos(float64(i)) / float64(i))
		v[2*i+1] = float32(math.Sin(float64(i)) / float64(i))
	}
	return v
}

// FoldInReg is the regularization of fold_in.onnx.
const FoldInReg = 0.5

// FoldIn returns the user vector fold_in.onnx gives seq, in float64: M
// times the sum of the vectors of seq's items, M being (YᵀY + FoldInReg I)⁻¹
// and Y the rows of MeanVectors.
func FoldIn(seq []int32) []float64 {
	y := MeanVectors()
	var a, b, d, s0, s1 float64 // YᵀY + FoldInReg I is [[a, b], [b, d]]
	for i := range MeanItems + 1 {
		x0, x1 := float64(y[2*i]), float64(y[2*i+1])
		a, b, d = a+x0*x0, b+x0*x1, d+x1*x1
	}
	a, d = a+FoldInReg, d+FoldInReg
	for _, id := range seq {
		s0, s1 = s0+float64(y[2*id]), s1+float64(y[2*id+1])
	}
	det := a*d - b*b
	return []float64{(d*s0 - b*s1) / det, (a*s1 - b*s0) / det}
}

// LinearW and LinearB are the weights and bias of linear_ranker.onnx: the
// score of a row of features x is x · LinearW + LinearB.
var LinearW = []float32{1, 2, -1, 0.5, 0.25, -0.5}

// LinearB is the bias of linear_ranker.onnx.
const LinearB = 0.125

// Linear scores rows of len(LinearW) features as linear_ranker.onnx does,
// up to rounding.
func Linear(features []float32) []float32 {
	n := len(features) / len(LinearW)
	out := make([]float32, n)
	for i := range n {
		s := float64(LinearB)
		for j, w := range LinearW {
			s += float64(features[i*len(LinearW)+j]) * float64(w)
		}
		out[i] = float32(s)
	}
	return out
}

const day = 86_400_000

// StreamEvents are testdata.py's STREAM_EVENTS, from which
// stream_golden.jsonl's stream inputs come: user, item, ts.
var StreamEvents = []dataset.Row{
	{User: "a", Item: "item1", TS: day}, {User: "a", Item: "item3", TS: 2 * day}, {User: "a", Item: "item2", TS: 3 * day},
	{User: "b", Item: "item3", TS: 3 * day}, {User: "e", Item: "item1", TS: 4 * day}, {User: "e", Item: "item7", TS: 4*day + 1},
	{User: "b", Item: "item1", TS: 5 * day}, {User: "c", Item: "item4", TS: 6 * day}, {User: "c", Item: "item3", TS: 9*day + 7},
	{User: "f", Item: "item8", TS: 10*day - 1}, {User: "d", Item: "item6", TS: 10 * day},
}

// RetentionEvents, RetentionDays and RetentionUsers are testdata.py's
// RETENTION_EVENTS, RETENTION_DAYS and RETENTION_USERS:
// stream_retention_golden.jsonl's case n is a request of RetentionUsers[n]
// at StreamTS to a gateway given RetentionEvents with a retention of
// RetentionDays days.
var (
	RetentionEvents = append(slices.Clone(StreamEvents), dataset.Row{User: "a", Item: "item5", TS: 9 * day})
	RetentionUsers  = []string{"a", "b"}
)

const RetentionDays = 7

// StreamTS is the time of stream_golden.jsonl's cases, testdata.py's
// STREAM_TS.
const StreamTS = 10 * day

// StreamFirstTS returns each internal ID's first event time in
// StreamEvents before StreamTS, math.MaxInt64 for none: first_ts.npy of a
// bundle whose golden cases are stream_golden.jsonl's, built on the events
// before them.
func StreamFirstTS() []int64 {
	first := make([]int64, MeanItems+1)
	for i := range first {
		first[i] = math.MaxInt64
	}
	for _, r := range StreamEvents {
		id, err := strconv.Atoi(strings.TrimPrefix(r.Item, "item"))
		if err != nil {
			panic(err)
		}
		if r.TS < StreamTS {
			first[id] = min(first[id], r.TS)
		}
	}
	return first
}
