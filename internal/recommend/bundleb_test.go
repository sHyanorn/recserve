package recommend

import (
	"bytes"
	"context"
	"encoding/json"
	"fmt"
	"os"
	"path/filepath"
	"testing"
	"time"

	"github.com/sHyanorn/recserve/internal/bundle"
	"github.com/sHyanorn/recserve/internal/dataset"
	"github.com/sHyanorn/recserve/internal/history"
	"github.com/sHyanorn/recserve/internal/shard"
)

// videoGamesFirstTest is the time of the first event of the Video_Games
// test split, 2022-07-16 (D056 point 1).
const videoGamesFirstTest = 1658003248622

// TestRealBundleB checks the bundle in RECSERVE_BUNDLE_B before
// TestRealDataQuality compares it with the baseline in a counted test read
// (make bench-bundles), without opening a test file. The bundle loads with
// the cutoff check against the first test event, and a copy with its cutoff
// at that event is rejected. Every item past the padding row has a non-zero
// vector, so the shards leave none out and its golden top-10 lists hold
// only items they retrieve (D028, revised for D056). Every golden case
// carries history_raw (D056 point 4). Its healthy pipeline, asked once after
// each golden case's history, reports no degradation, which the read
// requires; the time per request is logged. A bundle with an ONNX user
// encoder needs RECSERVE_ORT_LIB.
func TestRealBundleB(t *testing.T) {
	dir := os.Getenv("RECSERVE_BUNDLE_B")
	if dir == "" {
		t.Skip("RECSERVE_BUNDLE_B not set")
	}
	initORTIfSet(t)
	b, err := bundle.Load(dir, bundle.Options{FirstTestTS: videoGamesFirstTest})
	if err != nil {
		t.Fatal(err)
	}
	t.Cleanup(func() {
		if err := b.Close(); err != nil {
			t.Error(err)
		}
	})
	var zero int
	for _, n := range b.InvNorms[1:] {
		if n == 0 {
			zero++
		}
	}
	if zero > 0 {
		t.Errorf("%d of %d items have a zero vector", zero, len(b.InvNorms)-1)
	}
	requireCutoffRejected(t, dir, videoGamesFirstTest)

	data, err := os.ReadFile(filepath.Join(dir, "golden.jsonl"))
	if err != nil {
		t.Fatal(err)
	}
	h := history.NewMemory(0)
	var evs []history.Event
	var requests []dataset.Row
	for i, line := range bytes.Split(bytes.TrimSpace(data), []byte("\n")) {
		var c struct {
			HistoryRaw []string `json:"history_raw"`
			Top10      []int32  `json:"top10"`
		}
		if err := json.Unmarshal(line, &c); err != nil {
			t.Fatal(err)
		}
		if len(c.HistoryRaw) == 0 {
			t.Fatalf("golden case %d has no history_raw", i)
		}
		user := fmt.Sprint("golden", i)
		for j, item := range c.HistoryRaw {
			ts := int64(j + 1)
			evs = append(evs, history.Event{ID: history.EventID(user, item, ts, dataset.Kind), User: user, Item: item, TS: ts})
		}
		requests = append(requests, dataset.Row{User: user, Item: b.IDs[c.Top10[0]], TS: int64(len(c.HistoryRaw) + 1)})
	}
	if err := h.Append(context.Background(), evs); err != nil {
		t.Fatal(err)
	}
	cfg := shard.DefaultConfig
	cfg.Shards, cfg.Mode = 2, shard.Exact
	exact, err := shard.Build(b.Vectors, cfg)
	if err != nil {
		t.Fatal(err)
	}
	start := time.Now()
	if _, _, err := runCondition(New(b, h, exact), qualityCondition{name: "healthy", shards: exact}, requests); err != nil {
		t.Fatalf("healthy: not valid: %v", err)
	}
	t.Logf("healthy pipeline: %d requests, %v each", len(requests), time.Since(start)/time.Duration(len(requests)))
}
