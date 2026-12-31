package api

import (
	"context"
	"errors"
	"io"
	"log/slog"
	"net/http"
	"net/http/httptest"
	"slices"
	"strconv"
	"strings"
	"testing"

	"github.com/getkin/kin-openapi/openapi3"
	"github.com/getkin/kin-openapi/openapi3filter"
	"github.com/getkin/kin-openapi/routers"

	"github.com/sHyanorn/recserve/internal/bundle"
	"github.com/sHyanorn/recserve/internal/history"
	"github.com/sHyanorn/recserve/internal/recommend"
	"github.com/sHyanorn/recserve/internal/stock"
	"github.com/sHyanorn/recserve/internal/valkeyclient"
	"github.com/sHyanorn/recserve/internal/vec"
)

// contract checks exchanges with the handlers against docs/openapi.yaml.
type contract struct {
	t    *testing.T
	doc  *openapi3.T
	seen map[string]bool // "POST /v1/recommend 200"
	auth string          // the Authorization header of each request; none if empty
}

func loadContract(t *testing.T) *contract {
	t.Helper()
	doc, err := openapi3.NewLoader().LoadFromFile("../../docs/openapi.yaml")
	if err != nil {
		t.Fatal(err)
	}
	if err := doc.Validate(context.Background()); err != nil {
		t.Fatalf("docs/openapi.yaml: %v", err)
	}
	return &contract{t: t, doc: doc, seen: map[string]bool{}}
}

// do sends the request to h and fails the test unless h answers want and
// the response is one the file documents for the operation. The file
// must refuse the request exactly when want is 400.
func (c *contract) do(h http.Handler, method, path, body string, want int) *httptest.ResponseRecorder {
	c.t.Helper()
	return c.exchange(h, method, path, body, want, want == http.StatusBadRequest)
}

// beyondSchema is do for a request that h refuses with 400 by a bound no
// schema can state, one relative to the server clock or to another field:
// the file must take it, and state the bound in words.
func (c *contract) beyondSchema(h http.Handler, method, path, body string) {
	c.t.Helper()
	c.exchange(h, method, path, body, http.StatusBadRequest, false)
}

func (c *contract) exchange(h http.Handler, method, path, body string, want int, fileRefuses bool) *httptest.ResponseRecorder {
	c.t.Helper()
	item := c.doc.Paths.Value(path)
	if item == nil || item.GetOperation(method) == nil {
		c.t.Fatalf("%s %s is not in docs/openapi.yaml", method, path)
	}
	newRequest := func() *http.Request {
		r := httptest.NewRequest(method, path, strings.NewReader(body))
		if body != "" {
			r.Header.Set("Content-Type", "application/json")
		}
		if c.auth != "" {
			r.Header.Set("Authorization", c.auth)
		}
		return r
	}
	in := &openapi3filter.RequestValidationInput{
		Request: newRequest(),
		Route:   &routers.Route{Spec: c.doc, Path: path, PathItem: item, Method: method, Operation: item.GetOperation(method)},
		Options: &openapi3filter.Options{IncludeResponseStatus: true, AuthenticationFunc: openapi3filter.NoopAuthenticationFunc},
	}
	reqErr := openapi3filter.ValidateRequest(context.Background(), in)
	rec := httptest.NewRecorder()
	h.ServeHTTP(rec, newRequest())
	label := method + " " + path + " " + truncate(body)
	if rec.Code != want {
		c.t.Fatalf("%s: status %d, want %d: %s", label, rec.Code, want, rec.Body)
	}
	if refused := reqErr != nil; refused != fileRefuses {
		c.t.Errorf("%s: answered %d, and the file refuses the request: %v (%v)", label, want, refused, reqErr)
	}
	if err := openapi3filter.ValidateResponse(context.Background(), &openapi3filter.ResponseValidationInput{
		RequestValidationInput: in, Status: rec.Code, Header: rec.Header(), Body: io.NopCloser(strings.NewReader(rec.Body.String())),
		Options: in.Options,
	}); err != nil {
		reason, _, _ := strings.Cut(err.Error(), "\n") // the rest repeats the schema
		c.t.Errorf("%s: the response %d %s is not the documented one: %s", label, rec.Code, strings.TrimSpace(rec.Body.String()), reason)
	}
	c.seen[method+" "+path+" "+strconv.Itoa(rec.Code)] = true
	return rec
}

func truncate(s string) string {
	if len(s) > 60 {
		return s[:60] + "..."
	}
	return s
}

// The handlers answer as docs/openapi.yaml says. Every operation and status
// the file documents is driven through the real handlers, and each request
// and response is validated against the file: a response that drifts from
// it, a status it does not list, or a status it lists that no case reaches
// fails the test.
func TestOpenAPIContract(t *testing.T) {
	c := loadContract(t)
	const (
		rec = "/v1/recommend"
		sim = "/v1/similar"
		shf = "/v1/shelf"
		evs = "/v1/events"
		swp = "/v1/admin/swap"
		pre = "/v1/admin/preload"
		oos = "/v1/admin/out-of-stock"
	)
	big := `{"user_id":"` + strings.Repeat("x", MaxBody) + `","k":1}`

	s, _, _, _ := swapServer(t)
	h := s.Handler()
	c.do(h, http.MethodGet, "/livez", "", http.StatusOK)
	c.do(h, http.MethodGet, "/readyz", "", http.StatusServiceUnavailable)
	s.SetReady(true)
	c.do(h, http.MethodGet, "/readyz", "", http.StatusOK)

	c.do(h, http.MethodPost, rec, `{"user_id":"u","k":2}`, http.StatusOK) // no history, so no user vector: coverage null
	c.do(h, http.MethodPost, evs, `{"events":[{"user_id":"u","item_id":"a","ts":1700000000500,"kind":"view"},{"user_id":"u","item_id":"zz","ts":1700000000500}]}`, http.StatusAccepted)
	c.do(h, http.MethodPost, rec, `{"user_id":"u","k":4,"own":2,"ts":1700000001000,"exclude":["b"],"recent":["c"]}`, http.StatusOK)
	c.do(h, http.MethodPost, rec, `{"user_id":"u","k":4,"own":"auto","ts":1700000001000}`, http.StatusOK)
	for _, body := range []string{
		`{"user_id":"u","k":0}`,
		`{"user_id":"u","k":101}`,
		`{"user_id":"u","k":5,"own":-1}`,
		`{"user_id":"u","k":5,"own":101}`,
		`{"user_id":"u","k":5,"own":"many"}`,
		`{"user_id":"","k":5}`,
		`{"k":5}`,
		`{"user_id":"u","k":5,"extra":1}`,
		`{"user_id":"u","k":5,"ts":0}`,
		`{"user_id":"u","k":5,"category":""}`,
		`{"user_id":"u","k":5,"ts":1700000000}`, // seconds
		`{"user_id":"u","k":5,"recent":["a"` + strings.Repeat(`,"a"`, recommend.MaxRecent) + `]}`,
		`not json`,
	} {
		c.do(h, http.MethodPost, rec, body, http.StatusBadRequest)
	}
	c.beyondSchema(h, http.MethodPost, rec, `{"user_id":"u","k":5,"own":6}`) // own above k
	c.do(h, http.MethodPost, rec, `{"user_id":"u","k":5,"category":"Toys"}`, http.StatusNotFound)
	c.do(h, http.MethodPost, rec, big, http.StatusRequestEntityTooLarge)
	c.do(h, http.MethodPost, sim, `{"item_id":"a","k":4,"ts":1700000001000,"exclude":["b"]}`, http.StatusOK)
	c.do(h, http.MethodPost, sim, `{"item_id":"zz","k":4}`, http.StatusNotFound)
	for _, body := range []string{
		`{"item_id":"","k":5}`,
		`{"k":5}`,
		`{"item_id":"a","k":0}`,
		`{"item_id":"a","k":101}`,
		`{"item_id":"a","k":5,"ts":1700000000}`, // seconds
		`{"item_id":"a","k":5,"own":1}`,
		`not json`,
	} {
		c.do(h, http.MethodPost, sim, body, http.StatusBadRequest)
	}
	c.do(h, http.MethodPost, sim, `{"item_id":"`+strings.Repeat("x", MaxBody)+`","k":1}`, http.StatusRequestEntityTooLarge)
	shelf := s.ShelfHandler()
	c.do(shelf, http.MethodPost, shf, `{"bought":[{"item_id":"a","ts":1700000000000}]}`, http.StatusOK)
	c.do(shelf, http.MethodPost, shf, `{"bought":[{"item_id":"a","ts":1700000000}]}`, http.StatusBadRequest) // seconds
	c.do(shelf, http.MethodPost, shf, `{"user_id":"u","bought":[]}`, http.StatusBadRequest)
	c.do(shelf, http.MethodPost, shf, `{"bought":[`+strings.Repeat(`{"item_id":"a","ts":1700000000000},`, recommend.MaxRecent)+`{"item_id":"a","ts":1700000000000}]}`, http.StatusBadRequest)
	c.do(shelf, http.MethodPost, shf, `{"category":"Toys"}`, http.StatusNotFound)
	c.do(shelf, http.MethodPost, shf, `{"category":"`+strings.Repeat("x", MaxBody)+`"}`, http.StatusRequestEntityTooLarge)
	for _, body := range []string{
		`{"events":[]}`,
		`{"events":[{"user_id":"u","ts":1700000000005}]}`,
		`{"events":[{"user_id":"u","item_id":"a","ts":0}]}`,
		`{"events":[{"user_id":"u","item_id":"a","ts":1700000000}]}`,       // seconds
		`{"events":[{"user_id":"u","item_id":"a","ts":9007199254740994}]}`, // 2^53 + 2: the validator reads numbers as float64, where 2^53 + 1 is 2^53
		`{"events":[{"user_id":"u","item_id":"a","ts":1700000000005,"extra":1}]}`,
	} {
		c.do(h, http.MethodPost, evs, body, http.StatusBadRequest)
	}
	c.beyondSchema(h, http.MethodPost, evs, `{"events":[{"user_id":"u","item_id":"a","ts":1700000000000000}]}`) // microseconds
	c.do(h, http.MethodPost, evs, `{"events":[{"user_id":"`+strings.Repeat("x", MaxBody)+`","item_id":"a","ts":1700000000005}]}`, http.StatusRequestEntityTooLarge)

	admin := s.AdminHandler()
	c.do(admin, http.MethodPost, swp, `{"bundle":"v1"}`, http.StatusConflict)
	c.do(admin, http.MethodPost, swp, `{"bundle":"broken"}`, http.StatusUnprocessableEntity)
	c.do(admin, http.MethodPost, swp, `{"bundle":""}`, http.StatusBadRequest)
	c.do(admin, http.MethodPost, swp, `{"bundle":"v2","extra":1}`, http.StatusBadRequest)
	c.do(admin, http.MethodPost, swp, `{"bundle":"`+strings.Repeat("x", MaxBody)+`"}`, http.StatusRequestEntityTooLarge)
	s.Behind = func(b *bundle.Bundle) string {
		return "the histories lack events " + b.ModelVersion + " was built from"
	}
	c.do(admin, http.MethodPost, swp, `{"bundle":"v2"}`, http.StatusOK)
	s.Preload = func(files []string) (int, error) {
		if files[0] == "none" {
			return 0, errors.New("open none: no such file or directory")
		}
		return 7, nil
	}
	c.do(admin, http.MethodPost, pre, `{"files":["a","b"]}`, http.StatusOK)
	c.do(admin, http.MethodPost, pre, `{"files":["none"]}`, http.StatusUnprocessableEntity)
	c.do(admin, http.MethodPost, pre, `{"files":[]}`, http.StatusBadRequest)
	c.do(admin, http.MethodPost, pre, `{"files":["`+strings.Repeat("x", MaxBody)+`"]}`, http.StatusRequestEntityTooLarge)

	c.do(admin, http.MethodPost, oos, `{"items":["a"]}`, http.StatusNotImplemented)
	s.Stock = stock.New(nil)
	c.do(admin, http.MethodPost, oos, `{"items":["a","zz"]}`, http.StatusOK)
	c.do(admin, http.MethodPost, oos, `{"add":["b"],"remove":["zz"]}`, http.StatusOK)
	c.do(admin, http.MethodPost, oos, `{"items":[]}`, http.StatusOK)
	for _, body := range []string{`{}`, `{"items":null}`, `{"items":[""]}`, `{"items":[1]}`, `{"items":["a"],"extra":1}`} {
		c.do(admin, http.MethodPost, oos, body, http.StatusBadRequest)
	}
	c.beyondSchema(admin, http.MethodPost, oos, `{"items":["a"],"add":["b"]}`)
	c.beyondSchema(admin, http.MethodPost, oos, `{"add":["a","b"],"remove":["b"]}`)
	c.do(admin, http.MethodPost, oos, `{"add":["`+strings.Repeat("x", maxStockBody)+`"]}`, http.StatusRequestEntityTooLarge)
	down, err := valkeyclient.Open("127.0.0.1:1")
	if err != nil {
		t.Fatal(err)
	}
	defer down.Close()
	s.Stock = stock.New(down)
	c.do(admin, http.MethodPost, oos, `{"items":["a"]}`, http.StatusServiceUnavailable)

	// With a token: 401 with WWW-Authenticate unless the request has it.
	s.Token = testToken
	h = s.Handler()
	c.do(h, http.MethodPost, rec, `{"user_id":"u","k":1}`, http.StatusUnauthorized)
	c.do(h, http.MethodPost, sim, `{"item_id":"a","k":1}`, http.StatusUnauthorized)
	c.do(h, http.MethodPost, evs, eventsBody, http.StatusUnauthorized)
	c.auth = "Bearer " + testToken
	c.do(h, http.MethodPost, rec, `{"user_id":"u","k":1}`, http.StatusOK)
	c.do(h, http.MethodPost, evs, eventsBody, http.StatusAccepted)
	c.auth, s.Token = "", ""

	// Over the rate: 503 with Retry-After, before the pipeline.
	s.Limits = Limits{Rate: 1}
	h = s.Handler()
	c.do(h, http.MethodPost, rec, `{"user_id":"u","k":1}`, http.StatusOK)
	if got := c.do(h, http.MethodPost, rec, `{"user_id":"u","k":1}`, http.StatusServiceUnavailable).Header().Get("Retry-After"); got != "1" {
		t.Errorf("Retry-After %q", got)
	}
	c.do(h, http.MethodPost, sim, `{"item_id":"a","k":1}`, http.StatusServiceUnavailable)
	c.do(s.ShelfHandler(), http.MethodPost, shf, `{}`, http.StatusServiceUnavailable)

	// Shutting down: the bundle is closed.
	if err := s.Live.Close(); err != nil {
		t.Fatal(err)
	}
	s.Limits = Limits{}
	c.do(s.Handler(), http.MethodPost, rec, `{"user_id":"u","k":1}`, http.StatusServiceUnavailable)
	c.do(admin, http.MethodPost, swp, `{"bundle":"v2"}`, http.StatusServiceUnavailable)

	// Without swaps.
	s, _ = testServer(t)
	c.do(s.AdminHandler(), http.MethodPost, swp, `{"bundle":"v2"}`, http.StatusNotImplemented)
	c.do(s.AdminHandler(), http.MethodPost, pre, `{"files":["a"]}`, http.StatusNotImplemented)

	// The history store fails: 200, degraded, from the request's recent items.
	c.do(degradedServer(t, failingStore{history.NewMemory(0)}, io.Discard).Handler(), http.MethodPost, rec, `{"user_id":"u","k":3,"recent":["a"]}`, http.StatusOK)
	// It refuses writes: 503.
	c.do(degradedServer(t, fullStore{history.NewMemory(0)}, io.Discard).Handler(), http.MethodPost, evs, `{"events":[{"user_id":"u","item_id":"a","ts":1700000000005}]}`, http.StatusServiceUnavailable)

	// An unexpected error: a bundle that reads the stream state, on a
	// pipeline without one.
	m, err := vec.NewMatrix(2, []float32{0, 0, 1, 0, 0.9, 0.1, 0, 1, -1, 0})
	if err != nil {
		t.Fatal(err)
	}
	b := bundle.New(bundle.Manifest{ModelVersion: "v1", ItemCount: 4, Dim: 2, MaxSeqLen: 50, Stream: &bundle.Stream{PopularWindowMS: 1}},
		[]string{"", "a", "b", "c", "d"}, m, nil, nil, []int32{4, 3})
	store := history.NewMemory(0)
	s = New(live(t, b, store), store, slog.New(slog.NewTextHandler(io.Discard, nil)))
	h = s.Handler()
	c.do(h, http.MethodPost, rec, `{"user_id":"u","k":1}`, http.StatusInternalServerError)
	c.do(h, http.MethodPost, sim, `{"item_id":"a","k":1}`, http.StatusInternalServerError)
	c.do(s.ShelfHandler(), http.MethodPost, shf, `{}`, http.StatusInternalServerError)

	var missing []string
	for path, item := range c.doc.Paths.Map() {
		for method, op := range item.Operations() {
			for status := range op.Responses.Map() {
				if key := method + " " + path + " " + status; !c.seen[key] {
					missing = append(missing, key)
				}
			}
		}
	}
	slices.Sort(missing)
	if len(missing) > 0 {
		t.Errorf("documented and not exercised: %s", strings.Join(missing, "; "))
	}
}
