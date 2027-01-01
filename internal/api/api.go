// Package api serves the HTTP API of docs/SPEC.md §6.
package api

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"log/slog"
	"net/http"
	"strconv"
	"strings"
	"sync/atomic"
	"time"

	"github.com/prometheus/client_golang/prometheus"
	"github.com/prometheus/client_golang/prometheus/collectors"
	"github.com/prometheus/client_golang/prometheus/promhttp"
	"go.opentelemetry.io/otel/attribute"
	"go.opentelemetry.io/otel/trace"

	"github.com/sHyanorn/recserve/internal/bundle"
	"github.com/sHyanorn/recserve/internal/dataset"
	"github.com/sHyanorn/recserve/internal/events"
	"github.com/sHyanorn/recserve/internal/experiment"
	"github.com/sHyanorn/recserve/internal/history"
	"github.com/sHyanorn/recserve/internal/profiling"
	"github.com/sHyanorn/recserve/internal/recommend"
	"github.com/sHyanorn/recserve/internal/stock"
)

// MaxBody bounds a request body.
const MaxBody = 1 << 20

// MaxEvents bounds the events in one /v1/events request.
const MaxEvents = 1000

// DefaultEventsTimeout is the time /v1/events waits for its events to be
// accepted before it answers 503.
const DefaultEventsTimeout = 2 * time.Second

// tooEarly is the error for a time ts before dataset.MinTS, 1e11 ms, as a
// time in seconds is: read as milliseconds it lies in January 1970 (D085).
func tooEarly(ts int64) error {
	return fmt.Errorf("ts %d is before 1e11 ms, in 1973, so it looks like seconds; ts counts milliseconds since the Unix epoch", ts)
}

// MaxEventLead bounds how far after the server clock an event's time may
// be: a time in microseconds lies thousands of years ahead, where no
// request would read it (D078).
const MaxEventLead = dataset.MaxLead

// Server holds the handlers' dependencies.
type Server struct {
	Live *recommend.Live
	// History is the store the pipelines read.
	History history.Store
	// Events takes the events of POST /v1/events; New sets one that stores
	// them in History before it answers.
	Events events.Producer
	// EventsTimeout bounds the time Events may take; 0 for none.
	EventsTimeout time.Duration
	// Prepare loads, verifies and indexes the bundle in a directory, for
	// POST /v1/admin/swap; nil refuses swaps.
	Prepare func(dir string) (*recommend.Pipeline, error)
	// Behind says that the histories lack events the bundle was built
	// from, or is empty: the warning in the answer to a swap. Nil never
	// warns.
	Behind func(*bundle.Bundle) string
	// Preload adds the events of split files to the histories and returns
	// their number, for POST /v1/admin/preload; nil refuses it.
	Preload func(files []string) (int, error)
	// Stock is the list of the items out of stock that the pipelines read,
	// for POST /v1/admin/out-of-stock; nil refuses it.
	Stock *stock.Stock
	// Experiment assigns each recommend request's arm; New sets one
	// without an experiment.
	Experiment *experiment.Experiment
	// Exposures, if not nil, logs every answered recommend request.
	Exposures *Exposures
	// Token, if not empty, is the bearer token that POST /v1/recommend,
	// POST /v1/similar and POST /v1/events require, as Handler finds it
	// (D086).
	Token string
	// Limits turns recommend and similar requests, counted together, away
	// with 503 beyond a rate or a number in flight, as Handler finds it.
	Limits Limits
	gate   *gate
	// Retention is that of History, for the purchases of POST /v1/shelf.
	Retention time.Duration
	// ShelfKey is the key with which the shop signs these purchases; empty
	// takes none, and every answer is the best sellers (D411).
	ShelfKey string
	Now      func() time.Time
	Log      *slog.Logger

	ready           atomic.Bool
	requests        *prometheus.CounterVec
	armRequests     *prometheus.CounterVec
	shed            *prometheus.CounterVec
	latency         *prometheus.HistogramVec
	rankerTruncated prometheus.Counter
	rankerDropped   prometheus.Counter
	degraded        *prometheus.CounterVec
	cacheLookups    *prometheus.CounterVec
	swaps           *prometheus.CounterVec
	historyItems    *prometheus.CounterVec
	ownPlaces       *prometheus.CounterVec
	similarItems    *prometheus.CounterVec
	shelfRequests   *prometheus.CounterVec
	reg             *prometheus.Registry
}

// New returns a server that is not ready until SetReady(true).
func New(l *recommend.Live, h history.Store, log *slog.Logger) *Server {
	s := &Server{Live: l, History: h, Events: events.Direct{Store: h}, EventsTimeout: DefaultEventsTimeout, Experiment: experiment.None(), Now: time.Now, Log: log, reg: prometheus.NewRegistry()}
	s.requests = prometheus.NewCounterVec(prometheus.CounterOpts{
		Name: "recserve_http_requests_total", Help: "HTTP requests by route and status code.",
	}, []string{"route", "code"})
	s.armRequests = prometheus.NewCounterVec(prometheus.CounterOpts{
		Name: "recserve_arm_requests_total", Help: "Answered recommend requests by arm and by what ordered the items (ranker or retrieval).",
	}, []string{"arm", "ranking"})
	s.latency = prometheus.NewHistogramVec(prometheus.HistogramOpts{
		Name: "recserve_http_request_duration_seconds", Help: "Server-side request duration by route.",
		Buckets: prometheus.ExponentialBuckets(0.0005, 2, 14),
	}, []string{"route"})
	s.shed = prometheus.NewCounterVec(prometheus.CounterOpts{
		Name: "recserve_shed_total", Help: "Recommend and similar requests turned away with 503 by the admission limits: over the rate, or with too many in flight.",
	}, []string{"reason"})
	for _, r := range []string{shedRate, shedInFlight} {
		s.shed.WithLabelValues(r)
	}
	s.rankerTruncated = prometheus.NewCounter(prometheus.CounterOpts{
		Name: "recserve_ranker_truncated_requests_total", Help: "Requests with more candidates than the ranker takes.",
	})
	s.rankerDropped = prometheus.NewCounter(prometheus.CounterOpts{
		Name: "recserve_ranker_candidates_dropped_total", Help: "Candidates left out of ranking for want of ranker rows.",
	})
	s.degraded = prometheus.NewCounterVec(prometheus.CounterOpts{
		Name: "recserve_degraded_total", Help: "Responses that report each degradation reason, by route: recommend or similar.",
	}, []string{"route", "reason"})
	for _, r := range recommend.Reasons {
		s.degraded.WithLabelValues(routeRecommend, r)
	}
	for _, r := range recommend.SimilarReasons {
		s.degraded.WithLabelValues(routeSimilar, r)
	}
	s.cacheLookups = prometheus.NewCounterVec(prometheus.CounterOpts{
		Name: "recserve_cache_lookups_total", Help: "Result cache lookups by result: hit, miss, or error (the cache could not be read or written; answered as a miss).",
	}, []string{"result"})
	s.swaps = prometheus.NewCounterVec(prometheus.CounterOpts{
		Name: "recserve_swaps_total", Help: "Bundle swaps by result: ok, rejected (the bundle failed to prepare or is already active) or busy (another swap was running).",
	}, []string{"result"})
	for _, r := range []string{swapOK, swapRejected, swapBusy} {
		s.swaps.WithLabelValues(r)
	}
	s.historyItems = prometheus.NewCounterVec(prometheus.CounterOpts{
		Name: "recserve_history_items_total", Help: "Items of the histories that recommend requests read, by whether the bundle that served the request knows them: known, or unknown and left out (D090).",
	}, []string{"result"})
	for _, r := range []string{historyKnown, historyUnknown} {
		s.historyItems.WithLabelValues(r)
	}
	s.ownPlaces = prometheus.NewCounterVec(prometheus.CounterOpts{
		Name: "recserve_own_places_total", Help: "Places that answered recommend requests asked for with own, by whether the user's history had an item for them: filled, or unfilled and left to the other items (D092).",
	}, []string{"result"})
	for _, r := range []string{ownFilled, ownUnfilled} {
		s.ownPlaces.WithLabelValues(r)
	}
	s.similarItems = prometheus.NewCounterVec(prometheus.CounterOpts{
		Name: "recserve_similar_items_total", Help: "Items that /v1/similar answered, by source: cooc, bought with the asked item by enough customers to be shown (D415); popular, the best sellers of its category and of the shop, which fill the places left.",
	}, []string{"source"})
	for _, r := range []string{recommend.SourceCooc, recommend.SourcePopular} {
		s.similarItems.WithLabelValues(r)
	}
	s.shelfRequests = prometheus.NewCounterVec(prometheus.CounterOpts{
		Name: "recserve_shelf_requests_total", Help: "Shelf requests by the signature of their purchases: verified, unsigned, or wrong, made with another key than -shelf-key-file's (D411).",
	}, []string{"signature"})
	for _, r := range []string{shelfVerified, shelfUnsigned, shelfWrong} {
		s.shelfRequests.WithLabelValues(r)
	}
	s.reg.MustRegister(s.historyItems, s.ownPlaces, s.similarItems, s.shelfRequests, bundleInfo{s}, s.requests, s.armRequests, s.shed, s.latency, s.rankerTruncated, s.rankerDropped, s.degraded, s.cacheLookups, s.swaps,
		collectors.NewGoCollector(), collectors.NewProcessCollector(collectors.ProcessCollectorOpts{}))
	return s
}

// The routes whose responses can be degraded, as the metrics name them.
const (
	routeRecommend = "recommend"
	routeSimilar   = "similar"
)

// The results recserve_history_items_total counts.
const (
	historyKnown   = "known"
	historyUnknown = "unknown"
)

// The results recserve_own_places_total counts.
const (
	ownFilled   = "filled"
	ownUnfilled = "unfilled"
)

var (
	bundleInfoDesc = prometheus.NewDesc("recserve_bundle_info",
		"1, with the version of the bundle being served as its label (D090).", []string{"model_version"}, nil)
	newestEventDesc = prometheus.NewDesc("recserve_bundle_newest_event_timestamp_seconds",
		"Unix time of the newest event the bundle being served was built from, with its version as the label; absent for a bundle built before 0.2.0, which does not say (D104).", []string{"model_version"}, nil)
)

// bundleInfo is the metrics that name the bundle s serves and the end of its
// data. It asks at each scrape, so that a version swapped out leaves no
// series.
type bundleInfo struct{ s *Server }

// Describe implements prometheus.Collector.
func (bundleInfo) Describe(ch chan<- *prometheus.Desc) { ch <- bundleInfoDesc; ch <- newestEventDesc }

// Collect implements prometheus.Collector.
func (b bundleInfo) Collect(ch chan<- prometheus.Metric) {
	if b.s.Live == nil {
		return
	}
	p, release, err := b.s.Live.Acquire()
	if err != nil { // closed
		return
	}
	defer release()
	m := p.Bundle.Manifest
	ch <- prometheus.MustNewConstMetric(bundleInfoDesc, prometheus.GaugeValue, 1, m.ModelVersion)
	if m.NewestEventTS > 0 {
		ch <- prometheus.MustNewConstMetric(newestEventDesc, prometheus.GaugeValue, float64(m.NewestEventTS)/1000, m.ModelVersion)
	}
}

// Register adds metrics of other parts of the gateway to /metrics.
func (s *Server) Register(cs ...prometheus.Collector) { s.reg.MustRegister(cs...) }

// SetReady sets the readiness reported by /readyz.
func (s *Server) SetReady(v bool) { s.ready.Store(v) }

// Handler returns the HTTP handler. While the server is not ready, as when
// it is stopping, each response closes its connection, so that a client
// that keeps connections open goes to another instance (D045).
func (s *Server) Handler() http.Handler {
	mux := http.NewServeMux()
	s.gate = newGate(s.Limits)
	mux.Handle("POST /v1/recommend", s.instrument(routeRecommend, s.authorized(s.recommend)))
	mux.Handle("POST /v1/similar", s.instrument(routeSimilar, s.authorized(s.similar)))
	mux.Handle("POST /v1/events", s.instrument("events", s.authorized(s.events)))
	mux.HandleFunc("GET /livez", func(w http.ResponseWriter, _ *http.Request) { w.WriteHeader(http.StatusOK) })
	mux.HandleFunc("GET /readyz", func(w http.ResponseWriter, _ *http.Request) {
		if !s.ready.Load() {
			w.WriteHeader(http.StatusServiceUnavailable)
			return
		}
		w.WriteHeader(http.StatusOK)
	})
	mux.Handle("GET /metrics", promhttp.HandlerFor(s.reg, promhttp.HandlerOpts{}))
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if !s.ready.Load() {
			w.Header().Set("Connection", "close")
		}
		mux.ServeHTTP(w, r)
	})
}

// AdminHandler returns the handler of the admin API and the runtime's
// profiles, for a listener of its own: it has no authentication.
func (s *Server) AdminHandler() http.Handler {
	mux := http.NewServeMux()
	mux.Handle("POST /v1/admin/swap", s.instrument("admin_swap", s.swap))
	mux.Handle("POST /v1/admin/preload", s.instrument("admin_preload", s.preload))
	mux.Handle("POST /v1/admin/out-of-stock", s.instrument(routeOutOfStock, s.outOfStock))
	profiling.Handle(mux)
	return mux
}

type statusWriter struct {
	http.ResponseWriter
	code int
}

func (w *statusWriter) WriteHeader(code int) {
	w.code = code
	w.ResponseWriter.WriteHeader(code)
}

func (s *Server) instrument(route string, h func(http.ResponseWriter, *http.Request) error) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		start := time.Now()
		sw := &statusWriter{ResponseWriter: w, code: http.StatusOK}
		most := int64(MaxBody)
		switch route {
		case routeOutOfStock:
			most = maxStockBody
		case routeShelf:
			most = maxShelfBody
		}
		r.Body = http.MaxBytesReader(w, r.Body, most)
		if err := h(sw, r); err != nil {
			code := http.StatusInternalServerError
			var he httpError
			var tooLarge *http.MaxBytesError
			switch {
			case errors.As(err, &tooLarge): // before httpError: an oversized body's decode error comes wrapped as a bad request
				code = http.StatusRequestEntityTooLarge
			case errors.As(err, &he):
				code = he.code
			case errors.Is(err, recommend.ErrLiveClosed): // shutting down
				code = http.StatusServiceUnavailable
			case errors.Is(err, context.Canceled) && r.Context().Err() != nil:
				code = statusClientClosed
			case errors.Is(err, context.DeadlineExceeded) && r.Context().Err() != nil:
				code = http.StatusGatewayTimeout
			default:
				s.Log.Error("request failed", "route", route, "err", err)
			}
			if err := writeJSON(sw, code, map[string]string{"error": err.Error()}); err != nil {
				s.Log.Error("writing an error response failed", "route", route, "err", err)
			}
		}
		s.requests.WithLabelValues(route, strconv.Itoa(sw.code)).Inc()
		s.latency.WithLabelValues(route).Observe(time.Since(start).Seconds())
	})
}

// badRequest is err answered with 400.
func badRequest(err error) error { return httpError{http.StatusBadRequest, err} }

// httpError is an error answered with its own status code, not logged.
type httpError struct {
	code int
	error
}

func (e httpError) Unwrap() error { return e.error }

// statusClientClosed is recorded when the client went away before the reply (nginx's 499).
const statusClientClosed = 499

// writeJSON writes v as the body with the given status, or nothing if v
// cannot be encoded.
func writeJSON(w http.ResponseWriter, code int, v any) error {
	body, err := json.Marshal(v)
	if err != nil {
		return err
	}
	w.Header().Set("Content-Type", "application/json")
	w.WriteHeader(code)
	_, _ = w.Write(append(body, '\n')) //nolint:errcheck // the status line is sent; a failed write means the client has gone
	return nil
}

// decode reads exactly one JSON value with no unknown fields.
func decode(r io.Reader, v any) error {
	d := json.NewDecoder(r)
	d.DisallowUnknownFields()
	if err := d.Decode(v); err != nil {
		return badRequest(fmt.Errorf("body: %w", err))
	}
	if _, err := d.Token(); !errors.Is(err, io.EOF) {
		return badRequest(errors.New("body: trailing data"))
	}
	return nil
}

// RecommendRequest is the body of POST /v1/recommend.
type RecommendRequest struct {
	UserID  string    `json:"user_id"`
	K       int       `json:"k"`
	Own     OwnPlaces `json:"own"`
	TS      *int64    `json:"ts,omitempty"`
	Exclude []string  `json:"exclude,omitempty"`
	// Category, if there, is not empty: a page that has lost its category would show another's items.
	Category *string  `json:"category,omitempty"`
	Recent   []string `json:"recent,omitempty"` // the user's latest items, oldest first; the history when the stored one is unavailable
}

// OwnPlaces is how many of a request's k places go to items of the user's
// history: a number, or "auto" for as many as are likelier to be bought than
// the items that would stand there (D190).
type OwnPlaces struct {
	N    int
	Auto bool
}

// UnmarshalJSON reads a number or "auto".
func (o *OwnPlaces) UnmarshalJSON(data []byte) error {
	if string(data) == `"auto"` {
		o.Auto = true
		return nil
	}
	if err := json.Unmarshal(data, &o.N); err != nil {
		return fmt.Errorf(`own: want a number or "auto", got %s`, data)
	}
	return nil
}

// ParseRecommend decodes and validates a recommend request; now is used when ts is absent.
func ParseRecommend(r io.Reader, now int64) (recommend.Request, error) {
	var in RecommendRequest
	if err := decode(r, &in); err != nil {
		return recommend.Request{}, err
	}
	if in.UserID == "" {
		return recommend.Request{}, badRequest(errors.New("user_id is required"))
	}
	if in.K < 1 || in.K > recommend.MaxK {
		return recommend.Request{}, badRequest(fmt.Errorf("k must be in 1..%d", recommend.MaxK))
	}
	if in.Own.Auto {
		in.Own.N = in.K
	}
	if in.Own.N < 0 || in.Own.N > in.K {
		return recommend.Request{}, badRequest(fmt.Errorf("own must be in 0..k, %d", in.K))
	}
	if len(in.Recent) > recommend.MaxRecent {
		return recommend.Request{}, badRequest(fmt.Errorf("recent must hold at most %d items", recommend.MaxRecent))
	}
	ts, err := requestTime(in.TS, now)
	if err != nil {
		return recommend.Request{}, err
	}
	req := recommend.Request{User: in.UserID, K: in.K, Own: in.Own.N, OwnAuto: in.Own.Auto, TS: ts, Now: in.TS == nil, Exclude: in.Exclude, Recent: in.Recent}
	req.Category, err = category(in.Category)
	return req, err
}

// category returns a request's category, "" if it is absent.
func category(name *string) (string, error) {
	if name == nil {
		return "", nil
	}
	if *name == "" {
		return "", badRequest(errors.New("category is empty; leave it out for items of the whole shop"))
	}
	return *name, nil
}

// requestTime returns a request's ts, or now if it is absent.
func requestTime(ts *int64, now int64) (int64, error) {
	if ts == nil {
		return now, nil
	}
	// A time in seconds reads no event (D085), and near the smallest
	// int64 the popular read's ts - w would wrap (D071).
	if *ts < dataset.MinTS {
		return 0, badRequest(tooEarly(*ts))
	}
	return *ts, nil
}

func (s *Server) recommend(w http.ResponseWriter, r *http.Request) error {
	resp, err := s.answer(w, r, ParseRecommend)
	if err != nil {
		return err
	}
	return writeJSON(w, http.StatusOK, resp)
}

// answer runs the recommendation request that parse reads from r's body,
// under the admission limits, and counts it.
func (s *Server) answer(w http.ResponseWriter, r *http.Request, parse func(io.Reader, int64) (recommend.Request, error)) (recommend.Response, error) {
	now := s.Now()
	if !s.gate.allow(now) {
		return recommend.Response{}, s.turnAway(w, shedRate)
	}
	req, err := parse(r.Body, now.UnixMilli())
	if err != nil {
		return recommend.Response{}, err
	}
	// The slot is taken once the body is read: a client that holds back
	// its body holds no slot.
	if !s.gate.enter() {
		return recommend.Response{}, s.turnAway(w, shedInFlight)
	}
	defer s.gate.leave()
	req.Arm = s.Experiment.Assign(req.User)
	if req.Bought != nil { // a shelf's visitors have one name, and would all be in one arm
		req.Arm = experiment.None().Arms[0]
	}
	req.Own = min(req.Own, req.Arm.Own)
	resp, err := s.Live.Recommend(r.Context(), req)
	s.historyItems.WithLabelValues(historyKnown).Add(float64(resp.HistoryItems - resp.HistoryUnknown))
	s.historyItems.WithLabelValues(historyUnknown).Add(float64(resp.HistoryUnknown))
	s.countLookup(resp)
	if errors.Is(err, recommend.ErrUnknownCategory) {
		return recommend.Response{}, httpError{http.StatusNotFound, err}
	}
	if err != nil {
		return recommend.Response{}, err
	}
	if resp.Dropped > 0 {
		s.rankerTruncated.Inc()
		s.rankerDropped.Add(float64(resp.Dropped))
	}
	s.countDegraded(routeRecommend, resp)
	s.armRequests.WithLabelValues(resp.Arm, resp.Ranking).Inc()
	var own int // the own items come first
	for own < len(resp.Items) && resp.Items[own].Own {
		own++
	}
	s.ownPlaces.WithLabelValues(ownFilled).Add(float64(own))
	if !req.OwnAuto { // which asks for no number of places
		s.ownPlaces.WithLabelValues(ownUnfilled).Add(float64(req.Own - own))
	}
	if span := trace.SpanFromContext(r.Context()); span.IsRecording() {
		span.SetAttributes(attribute.String("recserve.arm", resp.Arm), attribute.String("recserve.ranking", resp.Ranking),
			attribute.String("recserve.model_version", resp.ModelVersion), attribute.Bool("recserve.cached", resp.Cached != nil && *resp.Cached),
			attribute.StringSlice("recserve.degraded", resp.Degraded))
	}
	if s.Exposures != nil && req.Bought == nil { // a shelf's request says of nobody who they are
		items := make([]string, len(resp.Items))
		for i, it := range resp.Items {
			items[i] = it.ID
		}
		s.Exposures.Log(Exposure{
			Time: now, UserID: req.User, TS: req.TS, Experiment: s.Experiment.Name, Arm: resp.Arm, Ranking: resp.Ranking,
			ModelVersion: resp.ModelVersion, Items: items, Own: own, Degraded: resp.Degraded, Cached: resp.Cached != nil && *resp.Cached,
		})
	}
	return resp, nil
}

// countLookup counts a response's cache lookup, if it made one.
func (s *Server) countLookup(resp recommend.Response) {
	if resp.Cached == nil { // set also when the request failed after the lookup
		return
	}
	result := "miss"
	switch {
	case resp.CacheErr != nil:
		result = "error"
		if !errors.Is(resp.CacheErr, context.DeadlineExceeded) {
			s.Log.Warn("result cache failed; answered as a miss", "err", resp.CacheErr)
		}
	case *resp.Cached:
		result = "hit"
	}
	s.cacheLookups.WithLabelValues(result).Inc()
}

// countDegraded counts what a response reports as degraded and logs the
// errors behind it.
func (s *Server) countDegraded(route string, resp recommend.Response) {
	for _, r := range resp.Degraded {
		s.degraded.WithLabelValues(route, r).Inc()
	}
	for _, f := range resp.Failures {
		s.Log.Warn("request degraded", "route", route, "reason", f.Reason, "err", f.Err)
	}
}

// SimilarRequest is the body of POST /v1/similar.
type SimilarRequest struct {
	ItemID  string   `json:"item_id"`
	K       int      `json:"k"`
	TS      *int64   `json:"ts,omitempty"`
	Exclude []string `json:"exclude,omitempty"`
}

// SimilarResponse holds the items that go with one item.
type SimilarResponse struct {
	Items        []recommend.Item    `json:"items"`
	ModelVersion string              `json:"model_version"`
	Degraded     []string            `json:"degraded"`
	Coverage     *recommend.Coverage `json:"coverage"` // always null, for clients that read it: no shard is searched (D415)
}

// ParseSimilar decodes and validates a similar request; now is used when ts is absent.
func ParseSimilar(r io.Reader, now int64) (recommend.SimilarRequest, error) {
	var in SimilarRequest
	if err := decode(r, &in); err != nil {
		return recommend.SimilarRequest{}, err
	}
	if in.ItemID == "" {
		return recommend.SimilarRequest{}, badRequest(errors.New("item_id is required"))
	}
	if in.K < 1 || in.K > recommend.MaxK {
		return recommend.SimilarRequest{}, badRequest(fmt.Errorf("k must be in 1..%d", recommend.MaxK))
	}
	ts, err := requestTime(in.TS, now)
	if err != nil {
		return recommend.SimilarRequest{}, err
	}
	return recommend.SimilarRequest{Item: in.ItemID, K: in.K, TS: ts, Exclude: in.Exclude}, nil
}

// similar answers with the items that go with one item (D100), under the
// limits of the recommend requests: 404 if the bundle does not know it.
func (s *Server) similar(w http.ResponseWriter, r *http.Request) error {
	now := s.Now()
	if !s.gate.allow(now) {
		return s.turnAway(w, shedRate)
	}
	req, err := ParseSimilar(r.Body, now.UnixMilli())
	if err != nil {
		return err
	}
	if !s.gate.enter() {
		return s.turnAway(w, shedInFlight)
	}
	defer s.gate.leave()
	resp, err := s.Live.Similar(r.Context(), req)
	if errors.Is(err, recommend.ErrUnknownItem) {
		return httpError{http.StatusNotFound, err}
	}
	if err != nil {
		return err
	}
	s.countDegraded(routeSimilar, resp)
	for _, it := range resp.Items {
		s.similarItems.WithLabelValues(it.Source).Inc()
	}
	if span := trace.SpanFromContext(r.Context()); span.IsRecording() {
		span.SetAttributes(attribute.String("recserve.model_version", resp.ModelVersion), attribute.StringSlice("recserve.degraded", resp.Degraded))
	}
	return writeJSON(w, http.StatusOK, SimilarResponse{Items: resp.Items, ModelVersion: resp.ModelVersion, Degraded: resp.Degraded})
}

// EventsRequest is the body of POST /v1/events.
type EventsRequest struct {
	Events []events.Event `json:"events"`
}

// EventsResponse reports how many events were accepted.
type EventsResponse struct {
	Accepted int `json:"accepted"`
	// Unknown counts the items of the events that the bundle does not hold.
	// Their events are kept for a later one (D032). It is absent once
	// the gateway stops and no bundle is active.
	Unknown *int `json:"unknown_items,omitempty"`
}

// checkEvents returns what is wrong with the first bad event of evs.
func checkEvents(evs []events.Event, now int64) error {
	for i, e := range evs {
		if err := e.Validate(); err != nil {
			return badRequest(fmt.Errorf("event %d: %w", i, err))
		}
		if e.TS < dataset.MinTS {
			return badRequest(fmt.Errorf("event %d: %w", i, tooEarly(e.TS)))
		}
		if e.TS > now+MaxEventLead.Milliseconds() {
			return badRequest(fmt.Errorf("event %d: ts %d is more than a day after the server clock, %d; ts counts milliseconds since the Unix epoch", i, e.TS, now))
		}
	}
	return nil
}

// events hands the request's events to the producer and answers 202 once
// it has accepted them all: stored, or acknowledged by the broker (D034).
// It answers 503 if the producer fails or takes longer than EventsTimeout;
// some of the events may then have been accepted, and sending them again
// is safe.
func (s *Server) events(w http.ResponseWriter, r *http.Request) error {
	var in EventsRequest
	if err := decode(r.Body, &in); err != nil {
		return err
	}
	if len(in.Events) == 0 || len(in.Events) > MaxEvents {
		return badRequest(fmt.Errorf("events must hold 1..%d events", MaxEvents))
	}
	if err := checkEvents(in.Events, s.Now().UnixMilli()); err != nil {
		return err
	}
	ctx := r.Context()
	if s.EventsTimeout > 0 {
		var cancel context.CancelFunc
		ctx, cancel = context.WithTimeout(ctx, s.EventsTimeout)
		defer cancel()
	}
	if err := s.Events.Produce(ctx, in.Events); err != nil {
		if ctxErr := r.Context().Err(); ctxErr != nil && errors.Is(err, ctxErr) {
			return err
		}
		s.Log.Warn("events not accepted", "err", err)
		return httpError{http.StatusServiceUnavailable, fmt.Errorf("events not accepted: %w", err)}
	}
	out := EventsResponse{Accepted: len(in.Events)}
	if p, release, err := s.Live.Acquire(); err == nil {
		defer release()
		unknown := map[string]bool{}
		for _, e := range in.Events {
			if _, ok := p.Bundle.Lookup(e.ItemID); !ok {
				unknown[e.ItemID] = true
			}
		}
		n := len(unknown)
		out.Unknown = &n
	}
	return writeJSON(w, http.StatusAccepted, out)
}

// Results of a swap, as recserve_swaps_total counts them.
const (
	swapOK       = "ok"
	swapRejected = "rejected"
	swapBusy     = "busy"
)

// SwapRequest is the body of POST /v1/admin/swap.
type SwapRequest struct {
	Bundle string `json:"bundle"` // the bundle's directory on the gateway's file system
}

// SwapResponse reports a completed swap.
type SwapResponse struct {
	ModelVersion string  `json:"model_version"`
	Previous     string  `json:"previous"`
	Items        int     `json:"items"`                  // of the bundle now active
	OldItems     int     `json:"previous_items"`         // of the bundle it replaced
	Missing      int     `json:"missing_items"`          // items of the previous bundle that the new one does not hold
	NewestEvent  string  `json:"newest_event,omitempty"` // the date at which the new bundle's data ends, if it says (D104)
	PrepareMS    float64 `json:"prepare_ms"`             // loading, verifying and indexing the bundle
	DrainMS      float64 `json:"drain_ms"`               // from activation until the previous bundle was closed
	// Warning says that the new bundle's data ends before the previous
	// one's or lacks events or most items of it, or that the histories lack events it was
	// built from.
	Warning string `json:"warning,omitempty"`
}

// swap prepares the bundle in the requested directory and activates it:
// 409 while another swap runs or if its version is active, 422 if it fails
// to load or verify; the active bundle then stays.
func (s *Server) swap(w http.ResponseWriter, r *http.Request) error {
	var in SwapRequest
	if err := decode(r.Body, &in); err != nil {
		return err
	}
	if in.Bundle == "" {
		return badRequest(errors.New("bundle is required"))
	}
	if s.Prepare == nil {
		return httpError{http.StatusNotImplemented, errors.New("swaps are not configured")}
	}
	var behind string
	res, err := s.Live.Swap(func() (*recommend.Pipeline, error) {
		p, err := s.Prepare(in.Bundle)
		if err == nil && s.Behind != nil {
			behind = s.Behind(p.Bundle)
		}
		return p, err
	})
	switch {
	case errors.Is(err, recommend.ErrSwapInProgress):
		s.swaps.WithLabelValues(swapBusy).Inc()
		return httpError{http.StatusConflict, err}
	case errors.Is(err, recommend.ErrLiveClosed):
		return err
	case err != nil:
		s.swaps.WithLabelValues(swapRejected).Inc()
		s.Log.Warn("swap rejected", "bundle", in.Bundle, "err", err)
		code := http.StatusUnprocessableEntity
		if errors.Is(err, recommend.ErrActive) {
			code = http.StatusConflict
		}
		return httpError{code, err}
	}
	s.swaps.WithLabelValues(swapOK).Inc()
	s.Log.Info("bundle swapped", "bundle", in.Bundle, "model_version", res.Version, "previous", res.Previous,
		"newest_event", res.Newest, "items", res.Items, "previous_items", res.OldItems, "missing_items", res.Missing, "prepare", res.Prepare, "drain", res.Drain)
	var warnings []string
	for _, w := range []string{res.Warning, behind} {
		if w != "" {
			s.Log.Warn(w, "model_version", res.Version)
			warnings = append(warnings, w)
		}
	}
	return writeJSON(w, http.StatusOK, SwapResponse{
		ModelVersion: res.Version, Previous: res.Previous,
		Items: res.Items, OldItems: res.OldItems, Missing: res.Missing, NewestEvent: res.Newest,
		PrepareMS: ms(res.Prepare), DrainMS: ms(res.Drain), Warning: strings.Join(warnings, "; "),
	})
}

func ms(d time.Duration) float64 { return float64(d) / float64(time.Millisecond) }
