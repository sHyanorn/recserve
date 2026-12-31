package api

import (
	"io"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
	"time"

	"github.com/prometheus/client_golang/prometheus/testutil"

	"github.com/sHyanorn/recserve/internal/fresh"
	"github.com/sHyanorn/recserve/internal/history"
	"github.com/sHyanorn/recserve/internal/recommend"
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
	s, _ := testServer(t) // the page of a may show b; popular d, c
	h := s.Handler()
	for _, c := range []struct {
		body string
		code int
		want string
	}{
		{`{"item_id":"a","k":1}`, 200, `{"items":[{"id":"b","score":1,"source":"cooc"}],"model_version":"v1","degraded":[],"coverage":null}`},
		{`{"item_id":"a","k":3,"exclude":["b","zz"]}`, 200, `{"items":[{"id":"d","score":1,"source":"popular"},{"id":"c","score":0.5,"source":"popular"}],"model_version":"v1","degraded":[],"coverage":null}`},
		{`{"item_id":"zz","k":3}`, 404, `{"error":"the bundle does not know the item: \"zz\", version v1"}`},
	} {
		if code, got := similar(t, h, c.body); code != c.code || got != c.want {
			t.Errorf("%s: %d %s, want %d %s", c.body, code, got, c.code, c.want)
		}
	}
	if row, best := testutil.ToFloat64(s.similarItems.WithLabelValues(recommend.SourceCooc)), testutil.ToFloat64(s.similarItems.WithLabelValues(recommend.SourcePopular)); row != 1 || best != 2 {
		t.Errorf("%v items counted by source cooc and %v by popular, want 1 and 2", row, best)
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

// What is degraded is counted under the route's own label.
func TestSimilarDegradedIsCounted(t *testing.T) {
	s := degradedServer(t, history.NewMemory(0), io.Discard)
	p, release, err := s.Live.Acquire()
	if err != nil {
		t.Fatal(err)
	}
	release()
	p.Fresh, p.FreshWindow = fresh.New(4), 10
	if code, got := similar(t, s.Handler(), `{"item_id":"a","k":1}`); code != http.StatusOK || !strings.Contains(got, `"degraded":["stream_window_empty"]`) {
		t.Errorf("with an empty window: %d %s, want 200 and stream_window_empty", code, got)
	}
	if n, other := testutil.ToFloat64(s.degraded.WithLabelValues("similar", recommend.StreamWindowEmpty)), testutil.ToFloat64(s.degraded.WithLabelValues("recommend", recommend.StreamWindowEmpty)); n != 1 || other != 0 {
		t.Errorf("%v similar and %v recommend answers counted as degraded, want 1 and 0", n, other)
	}
}
