package recommend

import (
	"bufio"
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"io/fs"
	"os"
	"path/filepath"
	"slices"
	"testing"

	"github.com/sHyanorn/recserve/internal/bundle"
	"github.com/sHyanorn/recserve/internal/dataset"
	"github.com/sHyanorn/recserve/internal/history"
	"github.com/sHyanorn/recserve/internal/onnx"
	"github.com/sHyanorn/recserve/internal/shard"
)

// a0Request is a line of the requests file tools/bundle/a0.py parity writes.
type a0Request struct {
	Row   string  `json:"row"`
	User  string  `json:"user"`
	TS    int64   `json:"ts"`
	Items []int32 `json:"items"`
}

// TestA0Parity checks gate A0's Python pipeline against this one
// (docs/DECISIONS.md, D065 point 10): every request of
// RECSERVE_A0_PARITY/requests.jsonl, P requests of the rows F0 and S3, is
// answered by the pipeline over B1 (RECSERVE_BUNDLE) for F0, or over B1s8
// (RECSERVE_BUNDLE_S8) with the stream state for S3, each with the row's
// ranker from ranker-<row>.onnx, and its 20 items must be a0.py's, in order.
// The mismatches are written to mismatches.jsonl beside the requests. Only
// the train and valid splits of RECSERVE_CATEGORY in RECSERVE_DATA are
// opened. B1's cutoff must precede the first valid event. B1s8's ranker,
// which no row uses, was trained on the whole valid split (point 3), so its
// cutoff is the last valid event and must precede one past it: B1s8 used no
// event after the valid split (point 9, amended 2026-11-30).
func TestA0Parity(t *testing.T) {
	dir := os.Getenv("RECSERVE_A0_PARITY")
	if dir == "" {
		t.Skip("RECSERVE_A0_PARITY not set")
	}
	// An earlier run's file must not stand for this one if it stops early.
	if err := os.Remove(filepath.Join(dir, "mismatches.jsonl")); err != nil && !errors.Is(err, fs.ErrNotExist) {
		t.Fatal(err)
	}
	data, category := os.Getenv("RECSERVE_DATA"), os.Getenv("RECSERVE_CATEGORY")
	initORTIfSet(t)
	var rows, valid []dataset.Row
	for _, split := range []string{"train", "valid"} {
		r, err := dataset.Read(filepath.Join(data, category+"."+split+".csv.gz"))
		if err != nil {
			t.Fatal(err)
		}
		rows = append(rows, r...)
		if split == "valid" {
			valid = r
		}
	}
	if len(valid) == 0 {
		t.Fatal("the valid split is empty, so no cutoff can be checked")
	}
	lastValid := int64(0)
	for _, r := range valid {
		lastValid = max(lastValid, r.TS)
	}
	b1, err := bundle.Load(os.Getenv("RECSERVE_BUNDLE"), bundle.Options{FirstTestTS: dataset.FirstTS(valid)})
	if err != nil {
		t.Fatal(err)
	}
	s8, err := bundle.Load(os.Getenv("RECSERVE_BUNDLE_S8"), bundle.Options{FirstTestTS: lastValid + 1})
	if err != nil {
		t.Fatal(err)
	}
	t.Cleanup(func() {
		for _, b := range []*bundle.Bundle{b1, s8} {
			if err := b.Close(); err != nil {
				t.Error(err)
			}
		}
	})
	if !slices.Equal(b1.IDs, s8.IDs) || !slices.Equal(b1.Vectors.Data, s8.Vectors.Data) {
		t.Fatal("B1 and B1s8 have different items or vectors, so a0.py's S3, on B1's, is not this S3")
	}
	store := history.NewMemory(0)
	evs := make([]history.Event, 0, len(rows))
	for _, r := range rows {
		evs = append(evs, history.Event{ID: history.EventID(r.User, r.Item, r.TS, dataset.Kind), User: r.User, Item: r.Item, TS: r.TS})
	}
	if err := store.Append(context.Background(), evs); err != nil {
		t.Fatal(err)
	}
	state, err := streamState(s8, store, rows)
	if err != nil {
		t.Fatal(err)
	}
	pipes := map[string]*Pipeline{}
	for row, b := range map[string]*bundle.Bundle{"F0": b1, "S3": s8} {
		model, err := os.ReadFile(filepath.Join(dir, "ranker-"+row+".onnx"))
		if err != nil {
			t.Fatal(err)
		}
		features := len(bundle.RankerFeatures) // B1 carries no ranker of its own (D065 point 3)
		if row == "S3" {
			features += len(bundle.RecencyFeatures)
		}
		rk, err := onnx.NewRanker(model, features, bundle.RankerRows)
		if err != nil {
			t.Fatal(err)
		}
		t.Cleanup(func() {
			if err := rk.Close(); err != nil {
				t.Error(err)
			}
		})
		p, err := newLocal(b, store, shard.DefaultConfig)
		if err != nil {
			t.Fatal(err)
		}
		p.rankWith = rk
		if row == "S3" {
			p.Fresh = state
		}
		pipes[row] = p
	}
	requests, err := os.ReadFile(filepath.Join(dir, "requests.jsonl"))
	if err != nil {
		t.Fatal(err)
	}
	var mismatches []byte
	n, bad := 0, 0
	sc := bufio.NewScanner(bytes.NewReader(requests))
	for sc.Scan() {
		var req a0Request
		if err := json.Unmarshal(sc.Bytes(), &req); err != nil {
			t.Fatal(err)
		}
		p := pipes[req.Row]
		resp, err := p.Recommend(context.Background(), Request{User: req.User, K: 20, TS: req.TS})
		if err != nil {
			t.Fatal(err)
		}
		if len(resp.Degraded) > 0 || resp.Ranking != RankedByRanker && len(resp.Items) > 0 {
			t.Fatalf("request %+v: degraded %v, ranking %s", req, resp.Degraded, resp.Ranking)
		}
		got := make([]int32, len(resp.Items))
		scores := make([]float64, len(resp.Items))
		for i, it := range resp.Items {
			got[i], _ = p.Bundle.Lookup(it.ID)
			scores[i] = it.Score
		}
		n++
		if !slices.Equal(got, req.Items) {
			bad++
			line, err := json.Marshal(map[string]any{"row": req.Row, "user": req.User, "ts": req.TS, "python": req.Items, "go": got, "go_scores": scores})
			if err != nil {
				t.Fatal(err)
			}
			mismatches = append(append(mismatches, line...), '\n')
		}
	}
	if err := sc.Err(); err != nil {
		t.Fatal(err)
	}
	if err := os.WriteFile(filepath.Join(dir, "mismatches.jsonl"), mismatches, 0o644); err != nil {
		t.Fatal(err)
	}
	t.Logf("%d requests, %d with other items", n, bad)
	if n == 0 || bad > 0 {
		t.Fail()
	}
}
