package api

import (
	"bytes"
	"encoding/json"
	"io"
	"net/http"
	"net/http/httptest"
	"slices"
	"strings"
	"testing"
	"time"

	"github.com/prometheus/client_golang/prometheus/testutil"

	"github.com/sHyanorn/recserve/internal/history"
)

const testToken = "0123456789abcdef"

// The headers of requests that a gateway with testToken answers 401.
var unauthorized = []struct{ name, header string }{
	{"no header", ""},
	{"another scheme", "Basic " + testToken},
	{"the scheme alone", "Bearer"},
	{"an empty token", "Bearer "},
	{"another token", "Bearer fedcba9876543210"},
	{"the last byte differs", "Bearer " + testToken[:len(testToken)-1] + "e"},
}

const eventsBody = `{"events":[{"user_id":"v","item_id":"a","ts":1700000000001,"kind":"view"}]}`

// watchedBody is a request body that records whether it was read.
type watchedBody struct {
	io.Reader
	read bool
}

func (b *watchedBody) Read(p []byte) (int, error) {
	b.read = true
	return b.Reader.Read(p)
}

// serve sends h a POST with the Authorization header auth, none if empty,
// and returns the response and whether h read the body.
func serve(h http.Handler, path, body, auth string) (*httptest.ResponseRecorder, bool) {
	b := &watchedBody{Reader: strings.NewReader(body)}
	r := httptest.NewRequest(http.MethodPost, path, b)
	if auth != "" {
		r.Header.Set("Authorization", auth)
	}
	w := httptest.NewRecorder()
	h.ServeHTTP(w, r)
	return w, b.read
}

// With a token, /v1/recommend, /v1/similar and /v1/events answer a request without
// "Authorization: Bearer <token>" 401, with WWW-Authenticate and the API's
// JSON error, without reading its body, and count it under its route; the
// scheme is matched in any case. The probes and /metrics answer without
// the header, and no token shows in a response or a log line (D086).
func TestBearerToken(t *testing.T) {
	var log bytes.Buffer
	s := degradedServer(t, history.NewMemory(0), &log)
	s.Token = testToken
	s.SetReady(true)
	h := s.Handler()
	var shown strings.Builder
	for _, c := range []struct {
		route, path, body string
		ok                int
	}{
		{"recommend", "/v1/recommend", recommendBody, http.StatusOK},
		{"similar", "/v1/similar", `{"item_id":"a","k":1}`, http.StatusOK},
		{"events", "/v1/events", eventsBody, http.StatusAccepted},
	} {
		for _, u := range unauthorized {
			w, read := serve(h, c.path, c.body, u.header)
			var out map[string]string
			err := json.Unmarshal(w.Body.Bytes(), &out)
			if w.Code != http.StatusUnauthorized || w.Header().Get("WWW-Authenticate") != "Bearer" || err != nil || out["error"] == "" || read {
				t.Errorf("%s, %s: %d, WWW-Authenticate %q, %s, body read %v; want 401, Bearer, a JSON error, the body unread",
					c.path, u.name, w.Code, w.Header().Get("WWW-Authenticate"), strings.TrimSpace(w.Body.String()), read)
			}
			shown.WriteString(w.Body.String())
		}
		for _, scheme := range []string{"Bearer", "bearer"} {
			if w, _ := serve(h, c.path, c.body, scheme+" "+testToken); w.Code != c.ok {
				t.Errorf("%s with %s and the token: %d %s, want %d", c.path, scheme, w.Code, strings.TrimSpace(w.Body.String()), c.ok)
			}
		}
		if n := testutil.ToFloat64(s.requests.WithLabelValues(c.route, "401")); n != float64(len(unauthorized)) {
			t.Errorf("%v requests to %s counted with 401, want %d", n, c.path, len(unauthorized))
		}
	}
	for _, path := range []string{"/livez", "/readyz", "/metrics"} {
		w := httptest.NewRecorder()
		h.ServeHTTP(w, httptest.NewRequest(http.MethodGet, path, nil))
		if w.Code != http.StatusOK {
			t.Errorf("%s without the token: %d, want 200", path, w.Code)
		}
		shown.WriteString(w.Body.String())
	}
	shown.WriteString(log.String())
	for _, token := range []string{testToken, "fedcba9876543210", testToken[:len(testToken)-1]} {
		if strings.Contains(shown.String(), token) {
			t.Errorf("%q shows in a response or the log", token)
		}
	}
}

// A request without the token is answered 401 before the admission limits
// (D050): with the one in-flight slot taken, or the rate spent, it gets
// 401 where a request with the token gets 503, and a 401 takes no slot
// and no share of the rate.
func TestBearerTokenBeforeTheLimits(t *testing.T) {
	const auth = "Bearer " + testToken
	t.Run("in flight", func(t *testing.T) {
		store := heldStore{Store: history.NewMemory(0), entered: make(chan struct{}, 1), release: make(chan struct{})}
		s := degradedServer(t, store, io.Discard)
		s.Token, s.Limits = testToken, Limits{InFlight: 1}
		h := s.Handler()
		held := make(chan int, 1)
		go func() {
			w, _ := serve(h, "/v1/recommend", recommendBody, auth)
			held <- w.Code
		}()
		<-store.entered
		for _, u := range unauthorized {
			if w, read := serve(h, "/v1/recommend", recommendBody, u.header); w.Code != http.StatusUnauthorized || read {
				t.Errorf("%s with the slot taken: %d, body read %v; want 401, unread", u.name, w.Code, read)
			}
		}
		if w, _ := serve(h, "/v1/recommend", recommendBody, auth); w.Code != http.StatusServiceUnavailable {
			t.Errorf("with the token and the slot taken: %d, want 503", w.Code)
		}
		close(store.release)
		if code := <-held; code != http.StatusOK {
			t.Errorf("the request holding the slot: %d, want 200", code)
		}
		if n := testutil.ToFloat64(s.shed.WithLabelValues(shedInFlight)); n != 1 {
			t.Errorf("%v requests counted as turned away in flight, want 1", n)
		}
	})
	t.Run("rate", func(t *testing.T) {
		s := degradedServer(t, history.NewMemory(0), io.Discard)
		s.Token, s.Limits = testToken, Limits{Rate: 1}
		s.Now = func() time.Time { return time.UnixMilli(1_700_000_001_000) } // one token, never refilled
		h := s.Handler()
		var headers []string
		var want []int
		for _, u := range unauthorized {
			headers, want = append(headers, u.header), append(want, http.StatusUnauthorized)
		}
		headers = append(headers, auth, auth, "")
		want = append(want, http.StatusOK, http.StatusServiceUnavailable, http.StatusUnauthorized)
		var got []int
		for _, a := range headers {
			w, _ := serve(h, "/v1/recommend", recommendBody, a)
			got = append(got, w.Code)
		}
		if !slices.Equal(got, want) {
			t.Errorf("codes %v, want %v: the 401s take no share of the rate, and one with the rate spent is still 401", got, want)
		}
		if n := testutil.ToFloat64(s.shed.WithLabelValues(shedRate)); n != 1 {
			t.Errorf("%v requests counted as over the rate, want 1", n)
		}
	})
}
