package main

import (
	"compress/gzip"
	"context"
	"errors"
	"fmt"
	"io"
	"net/http"
	"net/http/httptest"
	"os"
	"path/filepath"
	"slices"
	"strings"
	"sync"
	"sync/atomic"
	"testing"
	"time"
)

// fakeGateway answers like the gateway. Recommendations are served one at a
// time, as by a single busy core; stall, if set, runs before each of them.
func fakeGateway(t *testing.T, stall func(), status int) string {
	t.Helper()
	var mu sync.Mutex
	mux := http.NewServeMux()
	mux.HandleFunc("GET /readyz", func(http.ResponseWriter, *http.Request) {})
	mux.HandleFunc("POST /v1/recommend", func(w http.ResponseWriter, _ *http.Request) {
		mu.Lock()
		if stall != nil {
			stall()
		}
		mu.Unlock()
		w.WriteHeader(status)
		_, _ = w.Write([]byte(`{"items":[],"arm":"default","model_version":"v"}`)) //nolint:errcheck // loadgen may have given up on the request; the tests check what it received
	})
	mux.HandleFunc("POST /v1/events", func(w http.ResponseWriter, _ *http.Request) { w.WriteHeader(http.StatusAccepted) })
	s := httptest.NewServer(mux)
	t.Cleanup(s.Close)
	return strings.TrimPrefix(s.URL, "http://")
}

// testConfig offers 500 requests/s: a rate the tests reach with the race
// detector on while other packages' tests use the CPUs.
func testConfig(addr string) config {
	return config{
		addr: addr, rate: 500, warmup: 200 * time.Millisecond, duration: time.Second, conns: 16,
		work: &datasetWorkload{rows: []row{{"u", "i", 1}, {"v", "j", 2}}, k: 5, writeShare: 0.1},
	}
}

// The achieved rate counts the requests sent before the window ends, which
// a loaded machine sends late, so the run is checked for failed requests,
// and the rate on given counts: a request sent before the window ends and
// one sent after, and 500, 495 and 494 requests sent in the second.
func TestMeasure(t *testing.T) {
	cfg := testConfig(fakeGateway(t, nil, http.StatusOK))
	r, err := measure(context.Background(), cfg)
	if err != nil {
		t.Fatal(err)
	}
	if r.TargetRate != 500 || r.Achieved > 500 {
		t.Fatalf("target %v, achieved %v; want 500 requests/s", r.TargetRate, r.Achieved)
	}
	if n := r.Outcomes["busy"] + r.Outcomes["error"]; n > 0 {
		t.Fatalf("%d requests failed: %v", n, r.Problems)
	}
	// 500 measured requests, a tenth of them writes.
	if n := r.Outcomes["recommend_ok"] + r.Outcomes["events_ok"]; n < 495 || n > 500 || r.Outcomes["events_ok"] < 47 || r.Outcomes["events_ok"] > 53 {
		t.Fatalf("outcomes %v", r.Outcomes)
	}
	w, err := newWorker(context.Background(), cfg)
	if err != nil {
		t.Fatal(err)
	}
	for _, end := range []time.Time{time.Now().Add(time.Hour), time.Now()} {
		w.end = end
		w.handle(context.Background(), job{measured: true})
	}
	if w.sent != 1 {
		t.Fatalf("a request sent before the window ended and one after: %d counted as sent, want 1", w.sent)
	}
	for _, c := range []struct {
		sent     int
		problems []string
	}{{500, nil}, {495, nil}, {494, []string{"achieved 494/s, below 99% of the target"}}} {
		r := summarizeRun(cfg, []*worker{{sent: c.sent}})
		if r.TargetRate != 500 || r.Achieved != float64(c.sent) || r.Valid != (c.problems == nil) || !slices.Equal(r.Problems, c.problems) {
			t.Fatalf("%d sent: target %v, achieved %v, valid %v %v; want 500, %v, %v", c.sent, r.TargetRate, r.Achieved, r.Valid, r.Problems, c.sent, c.problems)
		}
	}
}

func TestStartLineGivesTheFirstDueTime(t *testing.T) {
	cfg := testConfig(fakeGateway(t, nil, http.StatusOK))
	var started strings.Builder
	cfg.started = &started
	r, err := measure(context.Background(), cfg)
	if err != nil {
		t.Fatal(err)
	}
	if want := fmt.Sprintf("start %d\n", r.Start.UnixMilli()); started.String() != want {
		t.Fatalf("got %q, want %q", started.String(), want)
	}
}

func TestFailuresMakeTheRunInvalid(t *testing.T) {
	r, err := measure(context.Background(), testConfig(fakeGateway(t, nil, http.StatusInternalServerError)))
	if err != nil {
		t.Fatal(err)
	}
	if r.Valid || r.Outcomes["error"] == 0 {
		t.Fatalf("valid %v, outcomes %v", r.Valid, r.Outcomes)
	}
}

// A recommendation that reports a degradation is an answer, counted apart
// from the others, and every recommendation counts under its version. The
// run is checked for failed requests; its rate, which a loaded machine
// lowers, is TestMeasure's.
func TestDegradedAndVersions(t *testing.T) {
	var n atomic.Int64
	mux := http.NewServeMux()
	mux.HandleFunc("GET /readyz", func(http.ResponseWriter, *http.Request) {})
	mux.HandleFunc("POST /v1/recommend", func(w http.ResponseWriter, _ *http.Request) {
		body := `{"items":[],"arm":"default","model_version":"b","degraded":[],"coverage":{"shards":2,"answered":2}}`
		if n.Add(1)%2 == 0 {
			body = `{"items":[],"arm":"default","model_version":"a","degraded":["shards_partial"],"coverage":{"shards":2,"answered":1}}`
		}
		_, _ = w.Write([]byte(body)) //nolint:errcheck // loadgen may have given up on the request; the test checks what it received
	})
	s := httptest.NewServer(mux)
	t.Cleanup(s.Close)
	cfg := testConfig(strings.TrimPrefix(s.URL, "http://"))
	cfg.work = &datasetWorkload{rows: []row{{"u", "i", 1}}, k: 5}
	r, err := measure(context.Background(), cfg)
	if err != nil {
		t.Fatal(err)
	}
	ok, degraded := r.Outcomes["recommend_ok"], r.Outcomes["recommend_degraded"]
	if n := r.Outcomes["busy"] + r.Outcomes["error"]; n > 0 || ok == 0 || degraded == 0 || ok+degraded < 495 {
		t.Fatalf("%d requests failed %v, outcomes %v", n, r.Problems, r.Outcomes)
	}
	if r.Versions["b"] != ok || r.Versions["a"] != degraded || len(r.Versions) != 2 {
		t.Fatalf("versions %v, outcomes %v", r.Versions, r.Outcomes)
	}
}

// Property 7: a stall of the gateway delays every request due during it,
// not only those in flight, and the latency shows it because it counts from
// when each request was due. The service time, which counts from the actual
// send as a closed-loop generator would, hides most of it on an idle
// machine: it is the broken variant, and the latency's check fails on it. A
// loaded machine slows the service time too, so the two are told apart on
// one request sent a second after it was due: its latency is its service
// time and that second.
func TestStallIsChargedToEveryDelayedRequest(t *testing.T) {
	const stall = 400 * time.Millisecond
	var n atomic.Int64
	addr := fakeGateway(t, func() {
		if n.Add(1) == 200 { // about 0.2 s into the measured second
			time.Sleep(stall)
		}
	}, http.StatusOK)
	r, err := measure(context.Background(), testConfig(addr))
	if err != nil {
		t.Fatal(err)
	}
	// About stall*rate = 200 requests were due during the stall, 40% of those
	// measured; most waited over 100 ms, while only 16 were in flight.
	const limit = 100_000 // µs
	if p := r.Latency["reply"].P90; p < limit {
		t.Errorf("p90 due to reply %.0f µs, want over %d", p, limit)
	}
	if p := r.Latency["send_lag"].P90; p < limit {
		t.Errorf("p90 send lag %.0f µs, want over %d", p, limit)
	}
	w, err := newWorker(context.Background(), testConfig(addr))
	if err != nil {
		t.Fatal(err)
	}
	w.handle(context.Background(), job{planned: time.Now().Add(-time.Second), measured: true})
	if len(w.reply) != 1 || w.lag[0] < int64(time.Second) || w.reply[0] != w.service[0]+w.lag[0] {
		t.Errorf("a request sent a second after it was due: latency %v, service time %v, send lag %v ns; want the lag over a second and the latency the sum", w.reply, w.service, w.lag)
	}
}

func TestWorkloadSpreadsWrites(t *testing.T) {
	w := &datasetWorkload{rows: []row{{`a"b`, "i", 7}}, k: 3, writeShare: 0.25}
	var writes []int
	for i := range 12 {
		path, body := w.request(i, nil)
		if path == "/v1/events" {
			writes = append(writes, i)
			if string(body) != `{"events":[{"user_id":"a\"b","item_id":"i","ts":7,"kind":"rating"}]}` {
				t.Fatalf("event body %s", body)
			}
		} else if string(body) != `{"user_id":"a\"b","k":3,"ts":7}` {
			t.Fatalf("recommend body %s", body)
		}
	}
	if len(writes) != 3 || writes[0] != 3 || writes[1] != 7 || writes[2] != 11 {
		t.Fatalf("writes at %v", writes)
	}
}

// With own every recommendation asks for that many own places, or "auto".
func TestWorkloadOwn(t *testing.T) {
	w := newDatasetWorkload([]row{{"u", "i", 7}}, 3, 0, 0, 1, 1)
	for _, own := range []string{"2", `"auto"`} {
		w.own = own
		if _, body := w.request(0, nil); string(body) != `{"user_id":"u","k":3,"own":`+own+`,"ts":7}` {
			t.Fatalf("recommend body %s", body)
		}
	}
}

func TestWokeLate(t *testing.T) {
	got := wokeLate(nil, 3500*time.Microsecond)
	if len(got) != 3 || got[0] != 3_500_000 || got[2] != 1_500_000 {
		t.Fatalf("got %v", got)
	}
}

// In the stream scenario each event gives its recommendation, then its
// write, cycling over the events with their times moved on by their span
// plus 1 ms.
func TestWorkloadStream(t *testing.T) {
	w := &datasetWorkload{rows: []row{{"u", "i", 1}, {"v", "j", 2}}, k: 3, stream: true}
	want := []string{
		`/v1/recommend {"user_id":"u","k":3,"ts":1}`,
		`/v1/events {"events":[{"user_id":"u","item_id":"i","ts":1,"kind":"rating"}]}`,
		`/v1/recommend {"user_id":"v","k":3,"ts":2}`,
		`/v1/events {"events":[{"user_id":"v","item_id":"j","ts":2,"kind":"rating"}]}`,
		`/v1/recommend {"user_id":"u","k":3,"ts":3}`,
		`/v1/events {"events":[{"user_id":"u","item_id":"i","ts":3,"kind":"rating"}]}`,
		`/v1/recommend {"user_id":"v","k":3,"ts":4}`,
	}
	for i, x := range want {
		if path, body := w.request(i, nil); path+" "+string(body) != x {
			t.Fatalf("request %d: %s %s, want %s", i, path, body, x)
		}
	}
}

// In the stream scenario the rates count recommendations: twice as many
// requests are sent, half of them writes. The achieved rate counts the
// requests sent before the window ends, which a loaded machine sends late,
// so it is checked on given counts: 500 requests sent in the second, and
// 440.
func TestMeasureStream(t *testing.T) {
	cfg := testConfig(fakeGateway(t, nil, http.StatusOK))
	cfg.rate, cfg.per = 500, 2
	cfg.work = &datasetWorkload{rows: []row{{"u", "i", 1}, {"v", "j", 2}}, k: 5, stream: true}
	r, err := measure(context.Background(), cfg)
	if err != nil {
		t.Fatal(err)
	}
	if r.TargetRate != 250 || r.Achieved > 251 {
		t.Fatalf("target %v, achieved %v; want 250 recommendations/s", r.TargetRate, r.Achieved)
	}
	if n := r.Outcomes["busy"] + r.Outcomes["error"]; n > 0 {
		t.Fatalf("%d requests failed: %v", n, r.Problems)
	}
	if ok, ev := r.Outcomes["recommend_ok"], r.Outcomes["events_ok"]; ok < 245 || ok > 250 || ev < 245 || ev > 250 {
		t.Fatalf("outcomes %v", r.Outcomes)
	}
	for _, c := range []struct {
		sent     int
		achieved float64
		problems []string
	}{{500, 250, nil}, {440, 220, []string{"achieved 220/s, below 99% of the target"}}} {
		r := summarizeRun(cfg, []*worker{{sent: c.sent}})
		if r.TargetRate != 250 || r.Achieved != c.achieved || r.Valid != (c.problems == nil) || !slices.Equal(r.Problems, c.problems) {
			t.Fatalf("%d sent: target %v, achieved %v, valid %v %v; want 250, %v, %v", c.sent, r.TargetRate, r.Achieved, r.Valid, r.Problems, c.achieved, c.problems)
		}
	}
}

func TestStreamTakesNoWritesOrRepeats(t *testing.T) {
	for _, extra := range []string{"-write-share=0.1", "-repeat=0.3"} {
		if err := run(context.Background(), []string{"-split", "x.csv.gz", "-stream", extra}, io.Discard); err == nil || !strings.Contains(err.Error(), "-stream") {
			t.Errorf("-stream %s: %v", extra, err)
		}
	}
}

// With -api-token-file every request carries "Authorization: Bearer
// <token>", the file's trailing newline dropped, and a gateway that
// requires it fails none; without the flag no request carries the header,
// as before. A file that holds no token is refused, naming it (D086).
func TestTokenFile(t *testing.T) {
	dir := t.TempDir()
	split := filepath.Join(dir, "split.csv.gz")
	f, err := os.Create(split)
	if err != nil {
		t.Fatal(err)
	}
	z := gzip.NewWriter(f)
	_, err = z.Write([]byte("user_id,parent_asin,rating,timestamp\nu,i,5.0,1700000000000\nv,j,5.0,1700000000001\n"))
	if err := errors.Join(err, z.Close(), f.Close()); err != nil {
		t.Fatal(err)
	}
	token, empty := filepath.Join(dir, "token"), filepath.Join(dir, "empty")
	if err := errors.Join(os.WriteFile(token, []byte("s3cret\n"), 0o600), os.WriteFile(empty, nil, 0o600)); err != nil {
		t.Fatal(err)
	}
	var mu sync.Mutex
	seen := map[string]int{} // requests by Authorization header
	gateway := http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		auth := r.Header.Get("Authorization")
		mu.Lock()
		seen[auth]++
		mu.Unlock()
		switch {
		case r.URL.Path == "/readyz":
		case auth != "Bearer s3cret":
			w.WriteHeader(http.StatusUnauthorized)
		case r.URL.Path == "/v1/events":
			w.WriteHeader(http.StatusAccepted)
		default:
			_, _ = w.Write([]byte(`{"items":[],"arm":"default","model_version":"v"}`)) //nolint:errcheck // loadgen may have given up on the request; the test checks what it received
		}
	})
	s := httptest.NewServer(gateway)
	t.Cleanup(s.Close)
	args := []string{"-addr", strings.TrimPrefix(s.URL, "http://"), "-split", split, "-rate", "100", "-warmup", "0s", "-duration", "200ms", "-conns", "2", "-write-share", "0.5"}
	for _, c := range []struct {
		flags []string
		auth  string
	}{
		{[]string{"-api-token-file", token}, "Bearer s3cret"},
		{nil, ""},
	} {
		err := run(context.Background(), append(slices.Clip(args), c.flags...), io.Discard)
		if c.auth != "" && err != nil && strings.Contains(err.Error(), "failed") {
			t.Errorf("%v: %v", c.flags, err)
		}
		mu.Lock()
		if len(seen) != 1 || seen[c.auth] == 0 {
			t.Errorf("%v: requests by Authorization header %v, want all with %q", c.flags, seen, c.auth)
		}
		clear(seen)
		mu.Unlock()
	}
	if err := run(context.Background(), append(slices.Clip(args), "-api-token-file", empty), io.Discard); err == nil || !strings.Contains(err.Error(), empty) {
		t.Errorf("an empty token file: %v", err)
	}
}
