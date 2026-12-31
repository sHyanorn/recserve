package api

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"log/slog"
	"math"
	"net/http"
	"net/http/httptest"
	"slices"
	"strings"
	"testing"
	"time"

	"github.com/prometheus/client_golang/prometheus/testutil"

	"github.com/sHyanorn/recserve/internal/bundle"
	"github.com/sHyanorn/recserve/internal/bundle/bundletest"
	"github.com/sHyanorn/recserve/internal/cache"
	"github.com/sHyanorn/recserve/internal/dataset"
	"github.com/sHyanorn/recserve/internal/events"
	"github.com/sHyanorn/recserve/internal/experiment"
	"github.com/sHyanorn/recserve/internal/fresh"
	"github.com/sHyanorn/recserve/internal/history"
	"github.com/sHyanorn/recserve/internal/infratest"
	"github.com/sHyanorn/recserve/internal/onnx"
	"github.com/sHyanorn/recserve/internal/onnx/onnxtest"
	"github.com/sHyanorn/recserve/internal/recommend"
	"github.com/sHyanorn/recserve/internal/shard"
	"github.com/sHyanorn/recserve/internal/vec"
)

func testServer(t *testing.T) (*Server, *httptest.Server) {
	t.Helper()
	m, err := vec.NewMatrix(2, []float32{0, 0, 1, 0, 0.9, 0.1, 0, 1, -1, 0})
	if err != nil {
		t.Fatal(err)
	}
	b := bundle.New(bundle.Manifest{ModelVersion: "v1", ItemCount: 4, Dim: 2, MaxSeqLen: 50},
		[]string{"", "a", "b", "c", "d"}, m, nil, nil, []int32{4, 3})
	b.Similar = make([]int32, 5*bundle.CoocWidth)
	b.Similar[bundle.CoocWidth] = 2 // b, on the page of a
	store := history.NewMemory(0)
	s := New(live(t, b, store), store, slog.New(slog.NewTextHandler(io.Discard, nil)))
	s.Now = func() time.Time { return time.UnixMilli(1_700_000_001_000) }
	ts := httptest.NewServer(s.Handler())
	t.Cleanup(ts.Close)
	return s, ts
}

func pipeline(t *testing.T, b *bundle.Bundle, h history.Store) *recommend.Pipeline {
	t.Helper()
	b.Behind = slices.Repeat([]float32{recommend.Crowd}, b.ItemCount+1) // so that a history is read
	s, err := shard.Build(b.Vectors, shard.DefaultConfig)
	if err != nil {
		t.Fatal(err)
	}
	return recommend.New(b, h, s)
}

// live serves a pipeline over b and h.
func live(t *testing.T, b *bundle.Bundle, h history.Store) *recommend.Live {
	t.Helper()
	return recommend.NewLive(pipeline(t, b, h), slog.New(slog.NewTextHandler(io.Discard, nil)))
}

func post(t *testing.T, url, body string) (int, map[string]any) {
	t.Helper()
	resp, err := http.Post(url, "application/json", strings.NewReader(body))
	if err != nil {
		t.Fatal(err)
	}
	var out map[string]any
	if err := json.Unmarshal(readBody(t, resp), &out); err != nil {
		t.Fatal(err)
	}
	return resp.StatusCode, out
}

// readBody reads and closes the body of resp.
func readBody(t *testing.T, resp *http.Response) []byte {
	t.Helper()
	b, err := io.ReadAll(resp.Body)
	if err := errors.Join(err, resp.Body.Close()); err != nil {
		t.Fatal(err)
	}
	return b
}

func ids(out map[string]any) []string {
	var r []string
	items, _ := out["items"].([]any)
	for _, it := range items {
		r = append(r, it.(map[string]any)["id"].(string))
	}
	return r
}

// Each answered recommend request is logged once, with its arm and what
// ordered its items: an arm that asks for the ranker on a bundle without
// one is ordered by retrieval, and the response and the log say so (D049).
func TestExposures(t *testing.T) {
	s, ts := testServer(t)
	e, err := experiment.Parse("ranker-v1", "control=retrieval:50,treatment=ranker:50")
	if err != nil {
		t.Fatal(err)
	}
	var log bytes.Buffer
	s.Experiment, s.Exposures = e, NewExposures(&log)
	// u1 is in bucket 4561, control; u2 in 5518, treatment.
	var answered []map[string]any
	for _, body := range []string{`{"user_id":"u1","k":2}`, `{"user_id":"u2","k":2}`, `{"user_id":"u2","k":2,"ts":1700000000005}`, `{"user_id":"u2","k":0}`} {
		code, out := post(t, ts.URL+"/v1/recommend", body)
		if code == http.StatusOK {
			answered = append(answered, out)
		}
	}
	s.Exposures.Close()
	lines := strings.Split(strings.TrimSpace(log.String()), "\n")
	if len(answered) != 3 || len(lines) != len(answered) {
		t.Fatalf("%d answered, %d exposures:\n%s", len(answered), len(lines), log.String())
	}
	for i, out := range answered {
		var x Exposure
		if err := json.Unmarshal([]byte(lines[i]), &x); err != nil {
			t.Fatal(err)
		}
		wantArm := map[bool]string{true: "control", false: "treatment"}[i == 0]
		if out["arm"] != wantArm || out["ranking"] != recommend.RankedByRetrieval || x.Arm != wantArm || x.Ranking != recommend.RankedByRetrieval {
			t.Errorf("request %d: response arm %v, ranking %v; exposure arm %q, ranking %q; want %s, retrieval", i, out["arm"], out["ranking"], x.Arm, x.Ranking, wantArm)
		}
		wantTS := map[bool]int64{true: 1_700_000_000_005, false: 1_700_000_001_000}[i == 2]
		if x.Experiment != "ranker-v1" || x.UserID != map[bool]string{true: "u1", false: "u2"}[i == 0] || x.TS != wantTS ||
			!x.Time.Equal(time.UnixMilli(1_700_000_001_000)) || x.ModelVersion != "v1" || !slices.Equal(x.Items, ids(out)) || x.Cached {
			t.Errorf("request %d: exposure %+v, response %v", i, x, out)
		}
	}
	if n := testutil.ToFloat64(s.armRequests.WithLabelValues("treatment", recommend.RankedByRetrieval)); n != 2 {
		t.Errorf("recserve_arm_requests_total{arm=treatment,ranking=retrieval} = %v, want 2", n)
	}
}

// A queue that is full drops the exposure instead of waiting for the writer.
func TestExposuresDropWhenFull(t *testing.T) {
	r, w := io.Pipe() // nothing reads: the writer blocks on its first line
	e := NewExposures(w)
	for range ExposureQueue + 2 {
		e.Log(Exposure{UserID: "u"})
	}
	if n := testutil.ToFloat64(e.dropped); n < 1 {
		t.Fatalf("%v exposures dropped, want at least 1", n)
	}
	if err := r.Close(); err != nil { // the blocked write fails, and the rest
		t.Fatal(err)
	}
	e.Close()
}

func TestEventsThenRecommend(t *testing.T) {
	_, ts := testServer(t)
	code, out := post(t, ts.URL+"/v1/events", `{"events":[{"user_id":"u","item_id":"a","ts":1700000000500,"kind":"view"},{"user_id":"u","item_id":"zz","ts":1700000000500,"kind":"view"},{"user_id":"v","item_id":"zz","ts":1700000000500}]}`)
	// zz is stored too, though no bundle knows it; requests ignore it, and the
	// answer counts it, once for its two events.
	if code != http.StatusAccepted || out["accepted"] != 3.0 || out["unknown_items"] != 1.0 || len(out) != 2 {
		t.Fatalf("events: %d %v, want 3 accepted and 1 unknown item", code, out)
	}
	if code, out := post(t, ts.URL+"/v1/events", `{"events":[{"user_id":"u","item_id":"a","ts":1700000000500}]}`); code != http.StatusAccepted || out["unknown_items"] != 0.0 {
		t.Fatalf("an event of an item the bundle knows: %d %v, want 0 unknown items", code, out)
	}
	code, out = post(t, ts.URL+"/v1/recommend", `{"user_id":"u","k":2}`)
	if code != http.StatusOK || out["model_version"] != "v1" {
		t.Fatalf("recommend: %d %v", code, out)
	}
	got := ids(out)
	if len(got) != 2 || got[0] != "b" {
		t.Fatalf("items %v; want b first (closest to a), a never", got)
	}
	// Before the event, the history is empty and popularity decides.
	_, out = post(t, ts.URL+"/v1/recommend", `{"user_id":"u","k":1,"ts":1700000000400}`)
	if got := ids(out); len(got) != 1 || got[0] != "d" {
		t.Fatalf("items at ts 400: %v", got)
	}
}

// A purchase that is ten minutes ahead of the gateway's clock, as where that
// clock is slow, is left out of an answer for now. A request that names a time,
// as a replay does, reads nothing at or after it (D183).
func TestAnEventAheadOfTheClock(t *testing.T) {
	_, ts := testServer(t)
	if code, out := post(t, ts.URL+"/v1/events", `{"events":[{"user_id":"u","item_id":"d","ts":1700000601000}]}`); code != http.StatusAccepted {
		t.Fatalf("events: %d %v", code, out)
	}
	if _, out := post(t, ts.URL+"/v1/recommend", `{"user_id":"u","k":4}`); len(ids(out)) != 3 || slices.Contains(ids(out), "d") {
		t.Errorf("items %v, want the three others than d, which was just bought", ids(out))
	}
	if _, out := post(t, ts.URL+"/v1/recommend", `{"user_id":"u","k":4,"ts":1700000001000}`); !slices.Contains(ids(out), "d") {
		t.Errorf("items %v at a time before the event, want d among them", ids(out))
	}
}

// A request's exclude keeps every item it names out of the answer, in any
// place of the list and next to an ID the bundle does not know, for a user
// with a history and one without; the items left fill the answer.
func TestExclude(t *testing.T) {
	_, ts := testServer(t)
	if code, out := post(t, ts.URL+"/v1/events", `{"events":[{"user_id":"u","item_id":"a","ts":1700000000500,"kind":"view"}]}`); code != http.StatusAccepted {
		t.Fatalf("events: %d %v", code, out)
	}
	for _, c := range []struct {
		user, exclude string
		want          []string
	}{
		{"u", `[]`, []string{"b", "c", "d"}},
		{"u", `["b","d"]`, []string{"c"}},
		{"u", `["zz","d","c"]`, []string{"b"}},
		{"w", `[]`, []string{"c", "d"}}, // the popular items
		{"w", `["zz","c","d"]`, nil},
	} {
		code, out := post(t, ts.URL+"/v1/recommend", fmt.Sprintf(`{"user_id":%q,"k":4,"exclude":%s}`, c.user, c.exclude))
		got := ids(out)
		slices.Sort(got)
		if code != http.StatusOK || !slices.Equal(got, c.want) {
			t.Errorf("%s without %s: %d %v, want %v", c.user, c.exclude, code, got, c.want)
		}
	}
}

func TestBadRequests(t *testing.T) {
	_, ts := testServer(t)
	for _, tc := range []struct{ path, body string }{
		{"/v1/recommend", `{"user_id":"u","k":0}`},
		{"/v1/recommend", `{"user_id":"","k":5}`},
		{"/v1/recommend", `{"user_id":"u","k":5,"extra":1}`},
		{"/v1/recommend", `{"user_id":"u","k":5}{}`},
		{"/v1/recommend", `not json`},
		{"/v1/events", `{"events":[]}`},
		{"/v1/events", `{"events":[{"user_id":"u","item_id":"a","ts":0}]}`},
		{"/v1/events", `{"events":[{"user_id":"u","item_id":"a","ts":9007199254740993}]}`}, // 2^53 + 1
		{"/v1/recommend", `{"user_id":"u","k":5}]`},
		{"/v1/recommend", `{"user_id":"u","k":5,"recent":["a"` + strings.Repeat(`,"a"`, recommend.MaxRecent) + `]}`},
	} {
		if code, _ := post(t, ts.URL+tc.path, tc.body); code != http.StatusBadRequest {
			t.Errorf("%s %.40s: status %d", tc.path, tc.body, code)
		}
	}
}

// A request time below 1e11 ms is refused with 400 (D085), the smallest
// int64 among them (D071). Accepted, that made the popular read's ts - w
// wrap to a time after every event, and events[lo:hi] with lo > hi panicked
// in the popular stage's goroutine, ending the process, with either state.
// A time past 2^53 is still taken (D033 point 3).
func TestRecommendTSBounds(t *testing.T) {
	for name, newState := range map[string]func(int) *fresh.State{"scan": fresh.New, "live": fresh.NewLive} {
		t.Run(name, func(t *testing.T) {
			m, err := vec.NewMatrix(2, []float32{0, 0, 1, 0, 0.9, 0.1, 0, 1, -1, 0})
			if err != nil {
				t.Fatal(err)
			}
			b := bundle.New(bundle.Manifest{ModelVersion: "v1", ItemCount: 4, Dim: 2, MaxSeqLen: 50},
				[]string{"", "a", "b", "c", "d"}, m, nil, nil, []int32{4, 3})
			st := newState(4)
			st.Add(fresh.Event{Item: 1, TS: 1}, fresh.Event{Item: 2, TS: 5})
			store := history.NewMemory(0)
			p := pipeline(t, b, store)
			p.Fresh, p.FreshWindow = st, 14*24*3600*1000
			log := slog.New(slog.NewTextHandler(io.Discard, nil))
			srv := httptest.NewServer(New(recommend.NewLive(p, log), store, log).Handler())
			defer srv.Close()
			for _, tc := range []struct {
				ts   int64
				want int
			}{{math.MinInt64, http.StatusBadRequest}, {0, http.StatusBadRequest}, {dataset.MinTS, http.StatusOK}, {math.MaxInt64, http.StatusOK}} {
				if code, out := post(t, srv.URL+"/v1/recommend", fmt.Sprintf(`{"user_id":"u","k":2,"ts":%d}`, tc.ts)); code != tc.want {
					t.Errorf("ts %d: status %d, want %d (%v)", tc.ts, code, tc.want, out)
				}
			}
		})
	}
}

func TestOversizedBody(t *testing.T) {
	_, ts := testServer(t)
	if code, _ := post(t, ts.URL+"/v1/recommend", `{"user_id":"`+strings.Repeat("x", MaxBody)+`","k":1}`); code != http.StatusRequestEntityTooLarge {
		t.Fatalf("status %d", code)
	}
}

func TestProbesAndMetrics(t *testing.T) {
	s, ts := testServer(t)
	get := func(path string) (int, string) {
		resp, err := http.Get(ts.URL + path)
		if err != nil {
			t.Fatal(err)
		}
		return resp.StatusCode, string(readBody(t, resp))
	}
	if code, _ := get("/readyz"); code != http.StatusServiceUnavailable {
		t.Fatalf("readyz before ready: %d", code)
	}
	s.SetReady(true)
	if code, _ := get("/readyz"); code != http.StatusOK {
		t.Fatalf("readyz: %d", code)
	}
	if code, _ := get("/livez"); code != http.StatusOK {
		t.Fatalf("livez: %d", code)
	}
	post(t, ts.URL+"/v1/recommend", `{"user_id":"u","k":1}`)
	if _, body := get("/metrics"); !strings.Contains(body, `recserve_http_requests_total{code="200",route="recommend"} 1`) {
		t.Fatalf("metrics lack the request:\n%s", body)
	}
}

func FuzzParseRecommend(f *testing.F) {
	f.Add([]byte(`{"user_id":"u","k":5,"ts":1700000000010,"exclude":["a"]}`))
	f.Add([]byte(`{"user_id":"u","k":101}`))
	f.Add([]byte(`{"user_id":"u","k":5,"ts":0}`))
	f.Add([]byte(`{"user_id":"u","k":5,"ts":-9223372036854775808}`))
	f.Fuzz(func(t *testing.T, body []byte) {
		req, err := ParseRecommend(bytes.NewReader(body), 1_700_000_000_007)
		if err != nil {
			return
		}
		if req.User == "" || req.K < 1 || req.K > recommend.MaxK || len(req.Recent) > recommend.MaxRecent || req.TS < dataset.MinTS {
			t.Fatalf("accepted invalid request %+v", req)
		}
	})
}

// A value that cannot be encoded fails writeJSON before anything is written,
// so the caller can still send an error status.
func TestWriteJSONWritesNothingOnFailure(t *testing.T) {
	rec := httptest.NewRecorder()
	if err := writeJSON(rec, http.StatusOK, map[string]float64{"score": math.NaN()}); err == nil {
		t.Fatal("NaN encoded")
	}
	if rec.Body.Len() != 0 || rec.Header().Get("Content-Type") != "" {
		t.Fatalf("wrote %q with headers %v", rec.Body.String(), rec.Header())
	}
}

// A request with more candidates than the ranker takes counts them: 10
// history items with 50 distinct co-occurring items each, 100 popular items
// and 200 from vector retrieval make more than bundle.RankerRows.
func TestRankerTruncationIsCounted(t *testing.T) {
	if err := onnx.Init(onnxtest.Lib(t)); err != nil {
		t.Fatal(err)
	}
	const n, dim = 3000, 2
	data := make([]float32, (n+1)*dim)
	for i := dim; i < len(data); i++ {
		data[i] = float32(math.Sin(float64(i)))
	}
	m, err := vec.NewMatrix(dim, data)
	if err != nil {
		t.Fatal(err)
	}
	raw := make([]string, n+1)
	cooc := make([]int32, (n+1)*bundle.CoocWidth)
	for i := 1; i <= n; i++ {
		raw[i] = fmt.Sprint("i", i)
		for j := range bundle.CoocWidth {
			cooc[i*bundle.CoocWidth+j] = int32(1 + (i*bundle.CoocWidth+j)%n)
		}
	}
	popular := make([]int32, bundle.PopularTop)
	for i := range popular {
		popular[i] = int32(n - i)
	}
	b := bundle.New(bundle.Manifest{ModelVersion: "v1", ItemCount: n, Dim: dim, MaxSeqLen: 50}, raw, m, cooc, bundletest.Counts(cooc), popular)
	if b.Ranker, err = onnx.NewRanker(onnxtest.Model(t, "linear_ranker.onnx"), len(bundle.RankerFeatures), bundle.RankerRows); err != nil {
		t.Fatal(err)
	}
	t.Cleanup(func() {
		if err := b.Close(); err != nil {
			t.Error(err)
		}
	})
	store := history.NewMemory(0)
	var evs []history.Event
	for i := range bundle.CoocSeeds {
		evs = append(evs, history.Event{ID: uint64(i), User: "u", Item: fmt.Sprint("i", 1+97*i), TS: int64(i)})
	}
	if err := store.Append(context.Background(), evs); err != nil {
		t.Fatal(err)
	}
	s := New(live(t, b, store), store, slog.New(slog.NewTextHandler(io.Discard, nil)))
	ts := httptest.NewServer(s.Handler())
	t.Cleanup(ts.Close)
	for range 2 {
		if code, out := post(t, ts.URL+"/v1/recommend", `{"user_id":"u","k":10,"ts":1700000000100}`); code != http.StatusOK || len(ids(out)) != 10 {
			t.Fatalf("%d %v", code, out)
		}
	}
	if got := testutil.ToFloat64(s.rankerTruncated); got != 2 {
		t.Fatalf("truncated requests %v, want 2", got)
	}
	if got := testutil.ToFloat64(s.rankerDropped); got <= 0 || math.Mod(got, 2) != 0 {
		t.Fatalf("dropped candidates %v, want a positive count, the same for both requests", got)
	}
}

// A user with a history gets a user vector, so both shards are searched; a
// user without one gets no vector retrieval, and coverage is null.
func TestCoverage(t *testing.T) {
	_, ts := testServer(t)
	post(t, ts.URL+"/v1/events", `{"events":[{"user_id":"u","item_id":"a","ts":1700000000500,"kind":"view"}]}`)
	for _, c := range []struct {
		user string
		want string
	}{{"u", `{"shards":2,"answered":2}`}, {"new", `null`}} {
		resp, err := http.Post(ts.URL+"/v1/recommend", "application/json", strings.NewReader(`{"user_id":"`+c.user+`","k":2}`))
		if err != nil {
			t.Fatal(err)
		}
		var out map[string]json.RawMessage
		if err := json.Unmarshal(readBody(t, resp), &out); err != nil {
			t.Fatal(err)
		}
		if got := string(out["coverage"]); got != c.want {
			t.Fatalf("%s: coverage %s, want %s", c.user, got, c.want)
		}
	}
}

// An event time more than a day after the server clock is refused with 400,
// and the error names the field, the time and its unit. A time in
// microseconds, 1.7e15 now, is below 2^53, and stored it would lie some
// 56,000 years ahead, where no request reads it (D078). A time up to a day
// ahead is taken.
func TestEventsRefuseTimesFarAhead(t *testing.T) {
	s, ts := testServer(t)
	now := time.UnixMilli(1_765_000_000_000)
	s.Now = func() time.Time { return now }
	ms, day := now.UnixMilli(), (24 * time.Hour).Milliseconds()
	for _, c := range []struct {
		ts   int64
		want int
	}{{ms * 1000, http.StatusBadRequest}, {ms + 23*day/24, http.StatusAccepted}, {ms + day, http.StatusAccepted}, {ms + day + 1, http.StatusBadRequest}} {
		code, out := post(t, ts.URL+"/v1/events", fmt.Sprintf(`{"events":[{"user_id":"u","item_id":"a","ts":%d}]}`, c.ts))
		if code != c.want {
			t.Errorf("ts %d: status %d, want %d (%v)", c.ts, code, c.want, out)
			continue
		}
		if msg := fmt.Sprint(out["error"]); code == http.StatusBadRequest && (!strings.Contains(msg, "ts "+fmt.Sprint(c.ts)) || !strings.Contains(msg, "milliseconds")) {
			t.Errorf("ts %d: the error %q does not name the field, its value and the unit", c.ts, msg)
		}
	}
}

// A time before 1e11 ms, in 1973, as a time in seconds is, is refused with
// 400 by both endpoints, with the message of a split file's (D085). Taken,
// a request in seconds read no event and an event in seconds lay before
// every stream window, with 200 or 202 and nothing to tell.
func TestTimesInSeconds(t *testing.T) {
	_, ts := testServer(t)
	const tail = " is before 1e11 ms, in 1973, so it looks like seconds; ts counts milliseconds since the Unix epoch"
	for _, c := range []struct {
		ts   int64
		want int
	}{{1_766_000_000, http.StatusBadRequest}, {dataset.MinTS - 1, http.StatusBadRequest}, {dataset.MinTS, http.StatusOK}} {
		for _, r := range []struct{ path, body, msg string }{
			{"/v1/recommend", fmt.Sprintf(`{"user_id":"u","k":2,"ts":%d}`, c.ts), fmt.Sprintf("ts %d", c.ts) + tail},
			{"/v1/events", fmt.Sprintf(`{"events":[{"user_id":"u","item_id":"a","ts":%d}]}`, c.ts), fmt.Sprintf("event 0: ts %d", c.ts) + tail},
		} {
			code, out := post(t, ts.URL+r.path, r.body)
			if c.want == http.StatusBadRequest && (code != c.want || out["error"] != r.msg) {
				t.Errorf("%s at %d: %d %v, want 400 with %q", r.path, c.ts, code, out, r.msg)
			}
			if c.want == http.StatusOK && code != http.StatusOK && code != http.StatusAccepted {
				t.Errorf("%s at %d: %d %v", r.path, c.ts, code, out)
			}
		}
	}
}

// fullStore refuses writes, as Valkey does once its memory is full.
type fullStore struct{ history.Store }

func (fullStore) Append(context.Context, []history.Event) error {
	return errors.New("OOM command not allowed when used memory > 'maxmemory'")
}

// A store that cannot take the events answers 503 and logs the error.
func TestEventsStoreFailure(t *testing.T) {
	var log bytes.Buffer
	ts := httptest.NewServer(degradedServer(t, fullStore{history.NewMemory(0)}, &log).Handler())
	defer ts.Close()
	code, out := post(t, ts.URL+"/v1/events", `{"events":[{"user_id":"u","item_id":"a","ts":1700000000500,"kind":"view"}]}`)
	if code != http.StatusServiceUnavailable || !strings.Contains(fmt.Sprint(out["error"]), "OOM") {
		t.Fatalf("status %d: %v", code, out)
	}
	if !strings.Contains(log.String(), "events not accepted") {
		t.Fatalf("log: %s", log.String())
	}
}

// stuckProducer accepts nothing until the context ends.
type stuckProducer struct{}

func (stuckProducer) Produce(ctx context.Context, _ []events.Event) error {
	<-ctx.Done()
	return ctx.Err()
}

// A producer that does not answer costs the request EventsTimeout, and the
// answer is 503.
func TestEventsTimeout(t *testing.T) {
	s, ts := testServer(t)
	s.Events, s.EventsTimeout = stuckProducer{}, 50*time.Millisecond
	start := time.Now()
	code, out := post(t, ts.URL+"/v1/events", `{"events":[{"user_id":"u","item_id":"a","ts":1700000000500,"kind":"view"}]}`)
	if code != http.StatusServiceUnavailable || time.Since(start) > 5*time.Second {
		t.Fatalf("status %d after %v: %v", code, time.Since(start), out)
	}
}

// Through Kafka, 202 means the topic holds one record per event sent, keyed
// by user, and nothing more: the history has not changed. An event sent
// twice is two records that decode to one event ID. While the topic does
// not exist the answer is 503, within the timeout, and 202 once it does.
func TestEventsThroughKafka(t *testing.T) {
	brokers, topic := infratest.KafkaBrokers(t), infratest.TopicName()
	s, ts := testServer(t)
	k, err := events.NewKafka(brokers, topic, time.Second)
	if err != nil {
		t.Fatal(err)
	}
	defer k.Close()
	s.Events, s.EventsTimeout = k, time.Second
	const body = `{"events":[{"user_id":"u","item_id":"a","ts":1700000000500,"kind":"view"}]}`

	start := time.Now()
	if code, out := post(t, ts.URL+"/v1/events", body); code != http.StatusServiceUnavailable || time.Since(start) > 5*time.Second {
		t.Fatalf("without the topic: status %d after %v: %v", code, time.Since(start), out)
	}
	infratest.CreateTopic(t, topic, 3)
	accepted := 0
	for deadline := time.Now().Add(time.Minute); accepted < 2; {
		code, out := post(t, ts.URL+"/v1/events", body)
		switch {
		case code == http.StatusAccepted:
			accepted++
		case code != http.StatusServiceUnavailable || time.Now().After(deadline):
			t.Fatalf("with the topic: status %d: %v", code, out)
		}
	}
	// Earlier attempts may have left records too: a 503 does not promise
	// that nothing was written.
	ids := map[uint64]bool{}
	for _, r := range infratest.Records(t, topic, 2) {
		e, err := events.Decode(r.Value)
		if err != nil || string(r.Key) != "u" {
			t.Fatalf("record key %q, value %q: %v", r.Key, r.Value, err)
		}
		ids[e.History().ID] = true
	}
	if len(ids) != 1 || !ids[history.EventID("u", "a", 1_700_000_000_500)] {
		t.Fatalf("event IDs %v", ids)
	}
	if got, _, err := s.History.Before(context.Background(), "u", 1_700_000_001_000, 0); err != nil || len(got) != 0 {
		t.Fatalf("the gateway wrote the history itself: %v, %v", got, err)
	}

	k.Close()
	if code, out := post(t, ts.URL+"/v1/events", body); code != http.StatusServiceUnavailable {
		t.Fatalf("after the producer closed: status %d: %v", code, out)
	}
}

// failingStore stores events but cannot read them.
type failingStore struct{ history.Store }

func (failingStore) Before(context.Context, string, int64, int) ([]string, []int64, error) {
	return nil, nil, errors.New("store down")
}

// blockingStore reads nothing until the request's context ends.
type blockingStore struct {
	history.Store
	entered chan struct{}
}

func (s blockingStore) Before(ctx context.Context, _ string, _ int64, _ int) ([]string, []int64, error) {
	close(s.entered)
	<-ctx.Done()
	return nil, nil, ctx.Err()
}

// degradedServer returns a server over testServer's bundle and store h,
// logging into log.
func degradedServer(t *testing.T, h history.Store, log io.Writer) *Server {
	t.Helper()
	m, err := vec.NewMatrix(2, []float32{0, 0, 1, 0, 0.9, 0.1, 0, 1, -1, 0})
	if err != nil {
		t.Fatal(err)
	}
	b := bundle.New(bundle.Manifest{ModelVersion: "v1", ItemCount: 4, Dim: 2, MaxSeqLen: 50},
		[]string{"", "a", "b", "c", "d"}, m, nil, nil, []int32{4, 3})
	return New(live(t, b, h), h, slog.New(slog.NewTextHandler(log, nil)))
}

// With the store failing, the response is 200, uses the request's recent
// items as the history, reports history_unavailable, counts it and logs the
// error.
func TestHistoryUnavailableUsesRecent(t *testing.T) {
	var log bytes.Buffer
	s := degradedServer(t, failingStore{history.NewMemory(0)}, &log)
	ts := httptest.NewServer(s.Handler())
	t.Cleanup(ts.Close)
	code, out := post(t, ts.URL+"/v1/recommend", `{"user_id":"u","k":3,"recent":["a","zz"]}`)
	if code != http.StatusOK {
		t.Fatalf("%d %v", code, out)
	}
	if got := ids(out); len(got) != 3 || got[0] != "b" || slices.Contains(got, "a") {
		t.Fatalf("items %v; want b first (closest to a), a never", got)
	}
	if d, _ := out["degraded"].([]any); len(d) != 1 || d[0] != recommend.HistoryUnavailable {
		t.Fatalf("degraded %v", out["degraded"])
	}
	if got := testutil.ToFloat64(s.degraded.WithLabelValues(routeRecommend, recommend.HistoryUnavailable)); got != 1 {
		t.Fatalf("counted %v", got)
	}
	if !strings.Contains(log.String(), "store down") || !strings.Contains(log.String(), "level=WARN") {
		t.Fatalf("log: %s", log.String())
	}
}

// A request cancelled by its client is answered 499, one past its caller's
// deadline 504; neither is a degradation.
func TestEndedRequestStatus(t *testing.T) {
	for _, c := range []struct {
		deadline bool
		want     int
	}{{false, statusClientClosed}, {true, http.StatusGatewayTimeout}} {
		store := blockingStore{history.NewMemory(0), make(chan struct{})}
		s := degradedServer(t, store, io.Discard)
		ctx, cancel := context.WithCancel(context.Background())
		if c.deadline {
			ctx, cancel = context.WithTimeout(context.Background(), 20*time.Millisecond)
		} else {
			go func() {
				<-store.entered
				cancel()
			}()
		}
		rec := httptest.NewRecorder()
		req := httptest.NewRequest(http.MethodPost, "/v1/recommend", strings.NewReader(`{"user_id":"u","k":3}`)).WithContext(ctx)
		s.Handler().ServeHTTP(rec, req)
		cancel()
		if rec.Code != c.want {
			t.Fatalf("deadline %v: status %d, want %d: %s", c.deadline, rec.Code, c.want, rec.Body.String())
		}
		for _, r := range recommend.Reasons {
			if got := testutil.ToFloat64(s.degraded.WithLabelValues(routeRecommend, r)); got != 0 {
				t.Fatalf("%s counted %v", r, got)
			}
		}
	}
}

// An encoder that fails gives a 200 without vector retrieval: the
// response reports encoder_error and null coverage, and the error is
// counted and logged.
func TestEncoderErrorDegrades(t *testing.T) {
	if err := onnx.Init(onnxtest.Lib(t)); err != nil {
		t.Fatal(err)
	}
	const n = onnxtest.MeanItems
	m, err := vec.NewMatrix(onnxtest.MeanDim, onnxtest.MeanVectors())
	if err != nil {
		t.Fatal(err)
	}
	raw := make([]string, n+1)
	for i := 1; i <= n; i++ {
		raw[i] = fmt.Sprint("i", i)
	}
	b := bundle.New(bundle.Manifest{ModelVersion: "v1", ItemCount: n, Dim: onnxtest.MeanDim, MaxSeqLen: 5}, raw, m, nil, nil, []int32{3, 7})
	if b.Encoder, err = onnx.NewEncoder(onnxtest.Model(t, "mean.onnx"), 5, onnxtest.MeanDim); err != nil {
		t.Fatal(err)
	}
	if err := b.Encoder.Close(); err != nil { // later calls fail with onnx.ErrClosed
		t.Fatal(err)
	}
	store := history.NewMemory(0)
	if err := store.Append(context.Background(), []history.Event{{ID: 1, User: "u", Item: "i1", TS: 1}}); err != nil {
		t.Fatal(err)
	}
	var log bytes.Buffer
	s := New(live(t, b, store), store, slog.New(slog.NewTextHandler(&log, nil)))
	ts := httptest.NewServer(s.Handler())
	t.Cleanup(ts.Close)
	code, out := post(t, ts.URL+"/v1/recommend", `{"user_id":"u","k":2,"ts":1700000000005}`)
	if code != http.StatusOK || out["coverage"] != nil {
		t.Fatalf("%d %v", code, out)
	}
	if got := ids(out); !slices.Equal(got, []string{"i3", "i7"}) {
		t.Fatalf("items %v, want the popular ones", got)
	}
	if d, _ := out["degraded"].([]any); len(d) != 1 || d[0] != recommend.EncoderError {
		t.Fatalf("degraded %v", out["degraded"])
	}
	if got := testutil.ToFloat64(s.degraded.WithLabelValues(routeRecommend, recommend.EncoderError)); got != 1 {
		t.Fatalf("counted %v", got)
	}
	if !strings.Contains(log.String(), onnx.ErrClosed.Error()) {
		t.Fatalf("log: %s", log.String())
	}
}

// Lookups are counted by result; without a cache nothing is counted.
func TestCacheLookupsAreCounted(t *testing.T) {
	s, ts := testServer(t)
	post(t, ts.URL+"/v1/recommend", `{"user_id":"u","k":2}`)
	p, release, err := s.Live.Acquire()
	if err != nil {
		t.Fatal(err)
	}
	release()
	p.Cache = cache.New[recommend.Response](10, time.Hour)
	for range 3 {
		if code, out := post(t, ts.URL+"/v1/recommend", `{"user_id":"u","k":2}`); code != http.StatusOK || len(ids(out)) != 2 {
			t.Fatalf("%d %v", code, out)
		}
	}
	for result, want := range map[string]float64{"miss": 1, "hit": 2} {
		if got := testutil.ToFloat64(s.cacheLookups.WithLabelValues(result)); got != want {
			t.Fatalf("%s: %v, want %v", result, got, want)
		}
	}
}

// brokenCache cannot be read or written.
type brokenCache struct{}

func (brokenCache) Get(context.Context, cache.Key) (recommend.Response, bool, error) {
	return recommend.Response{}, false, errors.New("cache down")
}

func (brokenCache) Put(context.Context, cache.Key, recommend.Response) error {
	return errors.New("cache down")
}

// A cache that fails is counted as an error; the response is complete and
// not degraded.
func TestCacheErrorIsCountedNotDegraded(t *testing.T) {
	s, ts := testServer(t)
	p, release, err := s.Live.Acquire()
	if err != nil {
		t.Fatal(err)
	}
	release()
	p.Cache = brokenCache{}
	code, out := post(t, ts.URL+"/v1/recommend", `{"user_id":"u","k":2}`)
	if code != http.StatusOK || len(ids(out)) != 2 || len(out["degraded"].([]any)) != 0 {
		t.Fatalf("%d %v", code, out)
	}
	for result, want := range map[string]float64{"error": 1, "miss": 0, "hit": 0} {
		if got := testutil.ToFloat64(s.cacheLookups.WithLabelValues(result)); got != want {
			t.Fatalf("%s: %v, want %v", result, got, want)
		}
	}
}

// A request that fails after its cache lookup is counted like any other.
func TestCacheLookupOfFailedRequestIsCounted(t *testing.T) {
	s, _ := testServer(t)
	p, release, err := s.Live.Acquire()
	if err != nil {
		t.Fatal(err)
	}
	release()
	p.Cache = cache.New[recommend.Response](10, time.Hour)
	if err := s.History.Append(context.Background(), []history.Event{{ID: 1, User: "u", Item: "a", TS: 1}}); err != nil {
		t.Fatal(err)
	}
	ctx, cancel := context.WithCancel(context.Background())
	cancel() // the history and the cache are read, then vector retrieval finds the context ended
	req := httptest.NewRequest(http.MethodPost, "/v1/recommend", strings.NewReader(`{"user_id":"u","k":2}`)).WithContext(ctx)
	rec := httptest.NewRecorder()
	s.Handler().ServeHTTP(rec, req)
	if rec.Code != 499 {
		t.Fatalf("status %d: %s", rec.Code, rec.Body)
	}
	if got := testutil.ToFloat64(s.cacheLookups.WithLabelValues("miss")); got != 1 {
		t.Fatalf("miss counted %v times, want 1", got)
	}
}
