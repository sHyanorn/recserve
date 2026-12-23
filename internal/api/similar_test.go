package api

import (
	"context"
	"fmt"
	"io"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
	"time"

	"github.com/prometheus/client_golang/prometheus/testutil"

	"github.com/sHyanorn/recserve/internal/cache"
	"github.com/sHyanorn/recserve/internal/history"
	"github.com/sHyanorn/recserve/internal/recommend"
	"github.com/sHyanorn/recserve/internal/vec"
)

// similar posts body to /v1/similar and returns the status and the answer.
func similar(t *testing.T, h http.Handler, body string) (int, string) {
	t.Helper()
	w := httptest.NewRecorder()
	h.ServeHTTP(w, httptest.NewRequest(http.MethodPost, "/v1/similar", strings.NewReader(body)))
	return w.Code, strings.TrimSpace(w.Body.String())
}

// The answer names each item's source and the bundle; an item the bundle
// does not know is a 404 that names both, which no metric counts as an
// error of the gateway's. The items are counted by source.
func TestSimilar(t *testing.T) {
	s, _ := testServer(t) // vectors a (1, 0), b (0.9, 0.1), c (0, 1), d (-1, 0), no co-occurrence; popular d, c
	h := s.Handler()
	for _, c := range []struct {
		body string
		code int
		want string
	}{
		{`{"item_id":"a","k":1}`, 200, `{"items":[{"id":"b","score":0.9938837341719244,"source":"vector"}],"model_version":"v1","degraded":[],"coverage":{"shards":2,"answered":2}}`},
		{`{"item_id":"a","k":3,"exclude":["b","zz"]}`, 200, `{"items":[{"id":"c","score":0,"source":"vector"},{"id":"d","score":-1,"source":"vector"}],"model_version":"v1","degraded":[],"coverage":{"shards":2,"answered":2}}`},
		{`{"item_id":"zz","k":3}`, 404, `{"error":"the bundle does not know the item: \"zz\", version v1"}`},
	} {
		if code, got := similar(t, h, c.body); code != c.code || got != c.want {
			t.Errorf("%s: %d %s, want %d %s", c.body, code, got, c.code, c.want)
		}
	}
	if n := testutil.ToFloat64(s.similarItems.WithLabelValues(recommend.SourceVector)); n != 3 {
		t.Errorf("%v items counted by source vector, want 3", n)
	}
	if n := testutil.ToFloat64(s.requests.WithLabelValues("similar", "404")); n != 1 {
		t.Errorf("%v requests counted with 404, want 1", n)
	}
}

// A malformed request is refused with 400, as a recommend request is.
func TestSimilarBadRequests(t *testing.T) {
	s, _ := testServer(t)
	h := s.Handler()
	for body, want := range map[string]string{
		`{"k":5}`:                                "item_id is required",
		`{"item_id":"a"}`:                        "k must be in 1..100",
		`{"item_id":"a","k":101}`:                "k must be in 1..100",
		`{"item_id":"a","k":5,"ts":1700000000}`:  "looks like seconds",
		`{"item_id":"a","k":5,"user_id":"u"}`:    "unknown field",
		`{"item_id":"a","k":5} {}`:               "trailing data",
		`{"item_id":"a","k":5,"exclude":["b",1]`: "body",
	} {
		if code, got := similar(t, h, body); code != http.StatusBadRequest || !strings.Contains(got, want) {
			t.Errorf("%s: %d %s, want 400 with %q", body, code, got, want)
		}
	}
}

// Similar and recommend requests share the admission limits.
func TestSimilarSharesTheLimits(t *testing.T) {
	s := degradedServer(t, history.NewMemory(0), io.Discard)
	s.Limits = Limits{Rate: 1}
	s.Now = func() time.Time { return time.UnixMilli(1_700_000_001_000) } // one token, never refilled
	h := s.Handler()
	if w, _ := serve(h, "/v1/recommend", recommendBody, ""); w.Code != http.StatusOK {
		t.Fatalf("the first request: %d", w.Code)
	}
	if code, got := similar(t, h, `{"item_id":"a","k":1}`); code != http.StatusServiceUnavailable {
		t.Errorf("a similar request with the rate spent: %d %s, want 503", code, got)
	}
	store := heldStore{Store: history.NewMemory(0), entered: make(chan struct{}, 1), release: make(chan struct{})}
	s = degradedServer(t, store, io.Discard)
	s.Limits = Limits{InFlight: 1}
	h = s.Handler()
	done := make(chan int, 1)
	go func() { w, _ := serve(h, "/v1/recommend", recommendBody, ""); done <- w.Code }()
	<-store.entered
	if code, got := similar(t, h, `{"item_id":"a","k":1}`); code != http.StatusServiceUnavailable {
		t.Errorf("a similar request with the slot taken: %d %s, want 503", code, got)
	}
	close(store.release)
	if code := <-done; code != http.StatusOK {
		t.Errorf("the request holding the slot: %d", code)
	}
}

// A second request for the same items is a hit, counted as a
// recommendation's lookups are; what is degraded is counted and logged under
// its own route.
func TestSimilarCacheAndDegradedAreCounted(t *testing.T) {
	var log strings.Builder
	s := degradedServer(t, history.NewMemory(0), &log)
	p, release, err := s.Live.Acquire()
	if err != nil {
		t.Fatal(err)
	}
	release()
	p.Cache = cache.New[recommend.Response](10, time.Hour)
	h := s.Handler()
	for range 2 {
		similar(t, h, `{"item_id":"a","k":1}`)
	}
	if misses, hits := testutil.ToFloat64(s.cacheLookups.WithLabelValues("miss")), testutil.ToFloat64(s.cacheLookups.WithLabelValues("hit")); misses != 1 || hits != 1 {
		t.Errorf("%v misses and %v hits, want 1 and 1", misses, hits)
	}
	p.Shards = brokenShards{p.Shards}
	if code, got := similar(t, h, `{"item_id":"b","k":1}`); code != http.StatusOK || !strings.Contains(got, `"degraded":["vector_error"]`) || !strings.Contains(got, `"answered":0`) {
		t.Errorf("without a shard: %d %s, want 200 and vector_error", code, got)
	}
	if n, other := testutil.ToFloat64(s.degraded.WithLabelValues("similar", recommend.VectorError)), testutil.ToFloat64(s.degraded.WithLabelValues("recommend", recommend.VectorError)); n != 1 || other != 0 {
		t.Errorf("%v similar and %v recommend answers counted as degraded, want 1 and 0", n, other)
	}
	if !strings.Contains(log.String(), "route=similar") || !strings.Contains(log.String(), "no shard") {
		t.Errorf("the log does not say what failed: %s", log.String())
	}
}

// brokenShards are shards whose searches fail.
type brokenShards struct{ recommend.Shards }

func (brokenShards) Search(context.Context, int, []float32, int, map[int32]bool) ([]vec.Hit, error) {
	return nil, fmt.Errorf("no shard")
}
