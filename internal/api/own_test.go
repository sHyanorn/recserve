package api

import (
	"bytes"
	"io"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
	"time"

	"github.com/prometheus/client_golang/prometheus/testutil"

	"github.com/sHyanorn/recserve/internal/bundle"
	"github.com/sHyanorn/recserve/internal/cache"
	"github.com/sHyanorn/recserve/internal/experiment"
	"github.com/sHyanorn/recserve/internal/history"
	"github.com/sHyanorn/recserve/internal/recommend"
)

// The answer to {"user_id":"u","k":4} after ownEvents, as commit 8b36190
// gave it before own existed, and its parts.
const (
	ownEvents = `{"events":[{"user_id":"u","item_id":"a","ts":1700000000001},{"user_id":"u","item_id":"b","ts":1700000000002},{"user_id":"u","item_id":"a","ts":1700000000003}]}`
	others    = `{"id":"c","score":0.03333333507180214},{"id":"d","score":-0.9666666388511658}`
	answerEnd = `],"arm":"default","ranking":"retrieval","model_version":"v1","degraded":[],"coverage":{"shards":2,"answered":2}}` + "\n"
	recorded  = `{"items":[` + others + answerEnd
)

// answer posts body to /v1/recommend and returns the answer's bytes.
func answer(t *testing.T, url, body string) string {
	t.Helper()
	resp, err := http.Post(url+"/v1/recommend", "application/json", strings.NewReader(body))
	if err != nil {
		t.Fatal(err)
	}
	return string(readBody(t, resp))
}

// Without own, and with own 0, the answer is byte for byte the recorded one,
// and the two requests are one entry of the cache.
func TestWithoutOwnAnswersAsBefore(t *testing.T) {
	s, ts := testServer(t)
	p, release, err := s.Live.Acquire()
	if err != nil {
		t.Fatal(err)
	}
	release()
	p.Cache = cache.New[recommend.Response](10, time.Hour)
	post(t, ts.URL+"/v1/events", ownEvents)
	for _, body := range []string{`{"user_id":"u","k":4}`, `{"user_id":"u","k":4,"own":0}`} {
		if got := answer(t, ts.URL, body); got != recorded {
			t.Errorf("%s: got %swant %s", body, got, recorded)
		}
	}
	if misses, hits := testutil.ToFloat64(s.cacheLookups.WithLabelValues("miss")), testutil.ToFloat64(s.cacheLookups.WithLabelValues("hit")); misses != 1 || hits != 1 {
		t.Errorf("%v misses and %v hits, want 1 and 1", misses, hits)
	}
}

// With own the user's items come first, marked, by their number of events;
// the places the history cannot fill go to the others and are counted, and
// so they do for a user without a history. The exposure gives how many of
// its items are the user's own.
func TestOwn(t *testing.T) {
	s, ts := testServer(t)
	var log bytes.Buffer
	s.Exposures = NewExposures(&log)
	post(t, ts.URL+"/v1/events", ownEvents)
	const a, b = `{"id":"a","score":2,"own":true}`, `{"id":"b","score":1,"own":true}`
	for _, c := range []struct{ body, items string }{
		{`{"user_id":"u","k":4,"own":1}`, a + "," + others},
		{`{"user_id":"u","k":4,"own":3}`, a + "," + b + "," + others},
		{`{"user_id":"u","k":4,"own":3,"exclude":["a"]}`, b + "," + others},
	} {
		if got, want := answer(t, ts.URL, c.body), `{"items":[`+c.items+answerEnd; got != want {
			t.Errorf("%s: got %swant %s", c.body, got, want)
		}
	}
	if got, want := answer(t, ts.URL, `{"user_id":"stranger","k":2,"own":2}`), answer(t, ts.URL, `{"user_id":"stranger","k":2}`); got != want {
		t.Errorf("a stranger's answer with own %swithout %s", got, want)
	}
	for result, want := range map[string]float64{ownFilled: 4, ownUnfilled: 5} {
		if got := testutil.ToFloat64(s.ownPlaces.WithLabelValues(result)); got != want {
			t.Errorf("%s %v, want %v", result, got, want)
		}
	}
	s.Exposures.Close()
	lines := strings.Split(strings.TrimSpace(log.String()), "\n")
	for i, want := range []string{`"items":["a","c","d"],"own":1,`, `"items":["a","b","c","d"],"own":2,`, `"items":["b","c","d"],"own":1,`, `"items":["d","c"],"degraded"`, `"items":["d","c"],"degraded"`} {
		if len(lines) != 5 || !strings.Contains(lines[i], want) {
			t.Fatalf("exposure %d of %d: want %s in\n%s", i, len(lines), want, log.String())
		}
	}
}

// When the stored history cannot be read, the own items are those of the
// request's recent items.
func TestOwnFromRecent(t *testing.T) {
	ts := httptest.NewServer(degradedServer(t, failingStore{history.NewMemory(0)}, io.Discard).Handler())
	t.Cleanup(ts.Close)
	want := `{"items":[{"id":"b","score":2,"own":true},{"id":"a","score":1,"own":true},`
	if got := answer(t, ts.URL, `{"user_id":"u","k":3,"own":2,"recent":["b","b","zz","a"]}`); !strings.HasPrefix(got, want) || !strings.Contains(got, `"degraded":["history_unavailable"]`) {
		t.Errorf("got %swant %s... and history_unavailable", got, want)
	}
}

// An arm with a number of own places bounds what its users' requests ask
// for and never raises it, and an arm without one leaves it.
func TestArmBoundsOwn(t *testing.T) {
	s, ts := testServer(t)
	e, err := experiment.Parse("ranker-v1", "control=ranker:50:0,treatment=ranker:50")
	if err != nil {
		t.Fatal(err)
	}
	s.Experiment = e
	// u1 is in bucket 4561, control; u2 in 5518, treatment.
	post(t, ts.URL+"/v1/events", `{"events":[{"user_id":"u1","item_id":"a","ts":1700000000001},{"user_id":"u2","item_id":"a","ts":1700000000001}]}`)
	for user, want := range map[string]bool{"u1": false, "u2": true} {
		if got := answer(t, ts.URL, `{"user_id":"`+user+`","k":3,"own":1}`); strings.Contains(got, `{"id":"a","score":1,"own":true}`) != want {
			t.Errorf("%s: %swant its own item a: %v", user, got, want)
		}
	}
	if s.Experiment, err = experiment.Parse("ranker-v1", "all=ranker:100:3"); err != nil {
		t.Fatal(err)
	}
	post(t, ts.URL+"/v1/events", `{"events":[{"user_id":"u2","item_id":"b","ts":1700000000002}]}`)
	if got := answer(t, ts.URL, `{"user_id":"u2","k":3,"own":1}`); strings.Count(got, `"own":true`) != 1 {
		t.Errorf("own 1 in an arm bounded by 3: %swant one own item", got)
	}
	if n := testutil.ToFloat64(s.ownPlaces.WithLabelValues(ownUnfilled)); n != 0 {
		t.Errorf("%v places the control arm withholds counted as unfilled", n)
	}
}

// "auto" is a number of places that the bundle's own.npy decides; the test
// server's bundle has none, so the answer is the one without own. No other
// word is taken, and "auto" asks for no number that could stay unfilled.
func TestOwnAuto(t *testing.T) {
	s, ts := testServer(t)
	post(t, ts.URL+"/v1/events", ownEvents)
	if got := answer(t, ts.URL, `{"user_id":"u","k":4,"own":"auto"}`); got != recorded {
		t.Errorf("got %swant %s", got, recorded)
	}
	p, release, err := s.Live.Acquire()
	if err != nil {
		t.Fatal(err)
	}
	defer release()
	p.Bundle.Own = make([]float32, len(bundle.RankerFeatures)+2) // without a ranker half of the places are own ones
	if got, want := answer(t, ts.URL, `{"user_id":"u","k":3,"own":"auto"}`), `{"items":[{"id":"a","score":2,"own":true},`+others+answerEnd; got != want {
		t.Errorf("got %swant %s", got, want)
	}
	if s.Experiment, err = experiment.Parse("ranker-v1", "all=ranker:100:0"); err != nil {
		t.Fatal(err)
	}
	if got := answer(t, ts.URL, `{"user_id":"u","k":3,"own":"auto"}`); strings.Contains(got, `"own"`) {
		t.Errorf("an arm without own places answers %s", got)
	}
	for result, want := range map[string]float64{ownFilled: 1, ownUnfilled: 0} {
		if got := testutil.ToFloat64(s.ownPlaces.WithLabelValues(result)); got != want {
			t.Errorf("%s %v, want %v", result, got, want)
		}
	}
	for _, own := range []string{`"many"`, `"5"`, `true`, `1.5`, `-1`, `4`} {
		resp, err := http.Post(ts.URL+"/v1/recommend", "application/json", strings.NewReader(`{"user_id":"u","k":3,"own":`+own+`}`))
		if err != nil {
			t.Fatal(err)
		}
		if body := readBody(t, resp); resp.StatusCode != http.StatusBadRequest || !strings.Contains(string(body), "own") {
			t.Errorf("own %s: %d %s", own, resp.StatusCode, body)
		}
	}
}
