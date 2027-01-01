// Package recommend runs the request path: history lookup, retrieval from
// several sources in parallel, the seen-item filter and deduplication,
// scoring and ranking with the bundle's ranker, and puts the user's own items
// first when the request asks for them. A user without a history gets the
// best sellers in order. Similar answers for an item in place of a user.
package recommend

import (
	"cmp"
	"context"
	"crypto/sha256"
	"encoding/binary"
	"errors"
	"fmt"
	"maps"
	"math"
	"slices"
	"sync"
	"sync/atomic"
	"time"

	"go.opentelemetry.io/otel"
	"golang.org/x/sync/singleflight"

	"github.com/sHyanorn/recserve/internal/breaker"
	"github.com/sHyanorn/recserve/internal/bundle"
	"github.com/sHyanorn/recserve/internal/cache"
	"github.com/sHyanorn/recserve/internal/experiment"
	"github.com/sHyanorn/recserve/internal/fresh"
	"github.com/sHyanorn/recserve/internal/history"
	"github.com/sHyanorn/recserve/internal/shard"
	"github.com/sHyanorn/recserve/internal/stock"
	"github.com/sHyanorn/recserve/internal/vec"
)

// Defaults for the request path.
const (
	MaxK          = 100
	VectorTop     = 200 // candidates from vector retrieval
	MaxRecent     = 500 // items in a request's recent list, and the latest stored events a request reads
	SourceCooc    = "cooc"
	SourcePopular = "popular"
	Crowd         = 7 // the users, the one who asks among them, whose events are behind an item for a history to be read by it (D420)
	Sellers       = 5 // the users who bought an item in the window for it to be a best seller there (D421)
)

// Degradation reasons reported in a response (docs/SPEC.md §5).
const (
	HistoryUnavailable = "history_unavailable"
	StockUnavailable   = "stock_unavailable"
	EncoderTimeout     = "encoder_timeout"
	EncoderError       = "encoder_error"
	VectorTimeout      = "vector_timeout"
	VectorError        = "vector_error"
	ShardsPartial      = "shards_partial"
	CoocTimeout        = "cooc_timeout"
	CoocError          = "cooc_error"
	PopularTimeout     = "popular_timeout"
	PopularError       = "popular_error"
	StreamWindowEmpty  = "stream_window_empty"
	StreamIncomplete   = "stream_incomplete"
	RankerTimeout      = "ranker_timeout"
	RankerError        = "ranker_error"
)

// Reasons lists the degradation reasons in the order a response reports them.
var Reasons = []string{
	HistoryUnavailable, StockUnavailable, EncoderTimeout, EncoderError, VectorTimeout, VectorError, ShardsPartial,
	CoocTimeout, CoocError, PopularTimeout, PopularError, StreamWindowEmpty, StreamIncomplete, RankerTimeout, RankerError,
}

// SimilarReasons lists those that an answer of Similar can report.
var SimilarReasons = []string{StockUnavailable, PopularTimeout, PopularError, StreamWindowEmpty, StreamIncomplete}

// Stages of a request, as the test hook names them.
const (
	stageHistory = "history"
	stageCache   = "cache"
	stageFlight  = "singleflight"
	stageEncoder = "encoder"
	stageVector  = "vector" // one call per shard
	stageCooc    = SourceCooc
	stagePopular = SourcePopular
	stageRanker  = "ranker"
)

// tracer makes a span for each stage of a request (D051); until a tracer
// provider is installed its spans record nothing.
var tracer = otel.Tracer("github.com/sHyanorn/recserve/internal/recommend")

// Budgets bounds the stages of a request (docs/SPEC.md §5). A stage that
// runs out of time is skipped or falls back, and the response says so; zero
// leaves a stage unbounded. Each shard search is bounded by Shard and by
// what is left of Retrieval.
type Budgets struct {
	History   time.Duration
	Encoder   time.Duration
	Retrieval time.Duration
	Shard     time.Duration
	Ranker    time.Duration
}

// DefaultBudgets are the budgets of docs/SPEC.md §5.
var DefaultBudgets = Budgets{
	History:   5 * time.Millisecond,
	Encoder:   30 * time.Millisecond, // a sequence model's; ALS's takes 0.01 ms (D122)
	Retrieval: 15 * time.Millisecond,
	Shard:     15 * time.Millisecond,
	Ranker:    15 * time.Millisecond,
}

// The sources' positions in the results of a request.
const (
	srcVector = iota
	srcCooc
	srcPopular
	srcCategory // the best sellers of the request's category
)

// Request is one recommendation request.
type Request struct {
	User string
	K    int
	// Own is how many of the K places go to items of the user's own history,
	// 0 to K (D092), or with OwnAuto at most how many: as many as are
	// likelier to be bought than the other items that would stand there
	// (D191).
	Own     int
	OwnAuto bool
	TS      int64 // only events strictly before TS are used
	// Now marks a request for the present, whose history has no end: an event
	// with a time after TS comes from a shop whose clock is ahead of this one,
	// and what the customer bought is bought (D183).
	Now     bool
	Exclude []string // raw item IDs never to return
	// Category, if not empty, is the one category that every item of the
	// answer is in (D306).
	Category string
	// Beside, if not empty and no category is named, is the item whose page the
	// user looks at. If nothing is read of their history they get what Similar
	// answers for it without what they have, if the bundle knows it (D443, D432).
	Beside string
	// Recent is the client's list of the user's latest items, oldest
	// first, used as the history when the stored one cannot be read.
	Recent []string
	// Bought, if not nil, holds the user's history in place of the
	// pipeline's store, which is not asked (D405).
	Bought history.Store
	// Arm is the user's arm; with mode Retrieval the ranker is not run.
	Arm experiment.Arm
}

// How a response's items were ordered (Response.Ranking).
const (
	RankedByRanker    = "ranker"    // by the bundle's ranker
	RankedByRetrieval = "retrieval" // by retrieval score
)

// Item is one recommended item.
type Item struct {
	ID string `json:"id"`
	// Score is what ordered the item among those with the same Own: the
	// ranker's or the retrieval score, or the item's events in the history.
	// With OwnAuto it is the ranker's, or one on its scale, for both.
	Score float64 `json:"score"`
	// Own is true for an item of the user's history (Request.Own).
	Own bool `json:"own,omitempty"`
	// Source is what named an item of Similar: SourceCooc or SourcePopular;
	// empty in a recommendation.
	Source string `json:"source,omitempty"`
}

// Response is the result of a request.
type Response struct {
	Items []Item `json:"items"`
	Arm   string `json:"arm"`
	// Ranking says what ordered the items not Own: RankedByRanker, or
	// RankedByRetrieval when the arm does not rank, the bundle has no
	// ranker, the user no history, or the ranker timed out or failed.
	Ranking      string    `json:"ranking"`
	ModelVersion string    `json:"model_version"`
	Degraded     []string  `json:"degraded"` // what was skipped or fell back, in the order of Reasons; empty if nothing
	Coverage     *Coverage `json:"coverage"` // nil when vector retrieval did not run
	// Dropped counts the candidates left out because the ranker takes at
	// most bundle.RankerRows; they are the ones with the lowest retrieval
	// scores.
	Dropped int `json:"-"`
	// Failures holds the errors behind Degraded, except timeouts.
	Failures []Failure `json:"-"`
	// Cached is true for a response from the cache, nil if the
	// pipeline has none or the history could not be read.
	Cached *bool `json:"-"`
	// HistoryItems counts the items of the user's history that the request
	// read, and HistoryUnknown those of them that the bundle does not
	// know, which are left out (D032, D090).
	HistoryItems, HistoryUnknown int `json:"-"`
	// CacheErr is the first error of reading or writing the cache. The
	// request went on as a miss and is not degraded by it.
	CacheErr error `json:"-"`
}

// Cache holds responses under the key of what they depend on. An error of
// either method costs the request nothing but the cache: it is answered as
// a miss.
type Cache interface {
	Get(ctx context.Context, k cache.Key) (Response, bool, error)
	Put(ctx context.Context, k cache.Key, r Response) error
}

// Coverage counts the shards searched for vector retrieval and those that
// answered in time. A category's items are searched as one (searchCategory).
type Coverage struct {
	Shards   int `json:"shards"`
	Answered int `json:"answered"`
}

// Failure is an error that degraded a response.
type Failure struct {
	Reason string
	Err    error
}

// degradation collects what a request skipped or fell back on.
type degradation struct {
	reasons  map[string]bool
	failures []Failure
}

// add records reason; err is kept unless it is a timeout or the refusal of
// an open circuit breaker, which reports its state itself.
func (d *degradation) add(reason string, err error) {
	if d.reasons == nil {
		d.reasons = map[string]bool{}
	}
	d.reasons[reason] = true
	if err != nil && !errors.Is(err, context.DeadlineExceeded) && !errors.Is(err, breaker.ErrOpen) {
		d.failures = append(d.failures, Failure{reason, err})
	}
}

// list returns the reasons in the order of Reasons.
func (d *degradation) list() []string {
	out := []string{}
	for _, r := range Reasons {
		if d.reasons[r] {
			out = append(out, r)
		}
	}
	return out
}

// timeoutOr returns timeout if err is a deadline's end, otherwise failed.
func timeoutOr(err error, timeout, failed string) string {
	if errors.Is(err, context.DeadlineExceeded) {
		return timeout
	}
	return failed
}

// within returns ctx bounded by d, or ctx unchanged if d is zero.
func within(ctx context.Context, d time.Duration) (context.Context, context.CancelFunc) {
	if d <= 0 {
		return ctx, func() {}
	}
	return context.WithTimeout(ctx, d)
}

// ended returns the request's own end, if it has ended: a request cancelled
// or past its caller's deadline fails instead of degrading.
func ended(ctx context.Context, stage string) error {
	if err := ctx.Err(); err != nil {
		return fmt.Errorf("%s: %w", stage, err)
	}
	return nil
}

// Ranker scores rows of candidate features, bundle.RankerFeatures in order,
// one score per row; higher is better.
type Ranker interface {
	Rank(ctx context.Context, features []float32) ([]float32, error)
}

// Shards is the bundle's item vectors split into shards, searched in this
// process (shard.Set) or on annshard replicas.
type Shards interface {
	// Config returns the settings the shards are built and searched with.
	Config() shard.Config
	// Search returns shard i's k items with the highest inner product with
	// q, best first, ties to the lower ID, without the IDs in seen. If ctx
	// ends first, the error wraps ctx's.
	Search(ctx context.Context, i int, q []float32, k int, seen map[int32]bool) ([]vec.Hit, error)
}

// Pipeline answers requests from one bundle and a history store.
type Pipeline struct {
	Bundle  *bundle.Bundle
	Shards  Shards // the bundle's item vectors, for vector retrieval
	History history.Store
	Budgets Budgets
	// Fresh, if not nil, is the event stream's state (D059) in the bundle's
	// internal IDs: at a request's time, its popular items over the window
	// before that time and the items co-occurring with the history replace
	// the bundle's popularity list and co-occurrence table. A bundle with a
	// stream window (D060) requires it and names the window; FreshWindow,
	// in milliseconds, is the window for a bundle that names none.
	Fresh       *fresh.State
	FreshWindow int64
	// FreshBehind, if not nil, says that Fresh lacks events of the events
	// topic, which each answer that reads it then reports (D103).
	FreshBehind func() bool
	// Stock, if not nil, is the list of the items out of stock, which no
	// answer holds, as if each request named them in Exclude (D112).
	Stock *stock.Stock
	// Release, if not nil, is called once the pipeline is closed, as
	// whatever lent it Fresh asks.
	Release func()
	// Cache, if not nil, holds responses that were not degraded. It may be
	// shared by pipelines over different bundles, in this process or, on
	// Valkey, in others: keys include the bundle version. Responses from it
	// may share their slices; callers must not modify them. A read runs
	// within what the history read left of Budgets.History, a write within
	// Budgets.History again.
	Cache Cache

	// flight lets the requests that miss the cache on one key at the same
	// time compute the response once (once). New sets it.
	flight *singleflight.Group
	// unsold is Stock's list as the last request read it. New sets it.
	unsold *atomic.Pointer[unsold]

	rankWith          Ranker // test only: replaces the bundle's ranker
	bundleCooc        bool   // test only: with Fresh, co-occurrence still from the bundle's table (condition S1)
	skipSeenFilter    bool   // test only: the broken variant of property 2
	keyWithoutVersion bool   // test only: the broken variant of property 5
	keyWithoutStock   bool   // test only: the broken variant that finds the answers of another list
	shardShare        bool   // test only: the broken variant of property 6, ceil(VectorTop/n) items per shard
	// scoreBundle, test only, is the broken variant of property 4: it
	// returns the bundle whose vectors score the candidates, read again
	// instead of the one the request started on.
	scoreBundle   func() *bundle.Bundle
	cacheDegraded bool // test only: the broken variant of property 10
	noFlight      bool // test only: the broken variant of property 11
	readAll       bool // test only: the broken variant that reads every item of a history
	// join, test only, runs when a request has joined the requests on its
	// cache key, before it computes or waits.
	join func()
	// stall, test only, runs at the start of a stage under the stage's
	// context; shard is the shard searched, -1 outside vector retrieval.
	// An error fails the stage.
	stall func(ctx context.Context, stage string, shard int) error
}

func (p *Pipeline) joined() {
	if p.join != nil {
		p.join()
	}
}

func (p *Pipeline) stalled(ctx context.Context, stage string, shard int) error {
	if p.stall == nil {
		return nil
	}
	return p.stall(ctx, stage, shard)
}

// New returns a pipeline over b and h that searches b's vectors in s.
func New(b *bundle.Bundle, h history.Store, s Shards) *Pipeline {
	return &Pipeline{Bundle: b, Shards: s, History: h, flight: new(singleflight.Group), unsold: new(atomic.Pointer[unsold])}
}

// Close closes the bundle, then calls Release.
func (p *Pipeline) Close() error {
	err := p.Bundle.Close()
	if p.Release != nil {
		p.Release()
	}
	return err
}

func (p *Pipeline) ranker() Ranker {
	if p.rankWith != nil {
		return p.rankWith
	}
	if p.Bundle.Ranker != nil {
		return p.Bundle.Ranker
	}
	return nil
}

type candidate struct {
	id    int32
	score float64 // source score, used when there is no user vector
}

// Recommend answers a request. Each stage runs within its budget; one that
// fails or runs out of time is skipped or falls back, and the response
// reports why. If ctx ends, the request fails with an error that wraps
// ctx.Err(). A request that fails after its cache lookup returns a response
// that holds Cached, CacheErr and the history's counts only, so the lookup
// can still be counted.
func (p *Pipeline) Recommend(ctx context.Context, req Request) (resp Response, err error) {
	if req.K <= 0 || req.K > MaxK {
		return Response{}, fmt.Errorf("k must be in 1..%d", MaxK)
	}
	if req.Own < 0 || req.Own > req.K {
		return Response{}, fmt.Errorf("own must be in 0..k, %d", req.K)
	}
	if len(req.Recent) > MaxRecent {
		return Response{}, fmt.Errorf("recent holds more than %d items", MaxRecent)
	}
	if p.Bundle.Stream != nil && p.Fresh == nil {
		return Response{}, fmt.Errorf("bundle %s reads the stream state, which the pipeline does not have", p.Bundle.ModelVersion)
	}
	in, err := p.category(req.Category)
	if err != nil {
		return Response{}, err
	}
	var d degradation
	p.reportBehind(&d)
	out := p.outOfStock(&d)
	// The history read and the cache read share one budget.
	hctx, cancel := within(ctx, p.Budgets.History)
	defer cancel()
	_, span := tracer.Start(ctx, stageHistory)
	hist, times, read, err := p.history(ctx, hctx, req, &d)
	span.End()
	if err != nil {
		return Response{}, err
	}
	// Of this request, also when its response is another's or the cache's.
	defer func() { resp.HistoryItems, resp.HistoryUnknown = read, read-len(hist) }()
	if req.Beside != "" && req.Category == "" {
		if known, _ := p.readable(req.TS, hist, times); len(known) == 0 {
			without := slices.Clone(req.Exclude)
			for _, id := range hist {
				without = append(without, p.Bundle.IDs[id])
			}
			resp, err := p.Similar(ctx, SimilarRequest{Item: req.Beside, K: req.K, TS: req.TS, Exclude: without})
			if !errors.Is(err, ErrUnknownItem) {
				resp.Arm, resp.Ranking = req.Arm.Name, RankedByRetrieval
				return resp, err
			}
		}
	}
	if p.Cache == nil || len(d.reasons) > 0 && !p.cacheDegraded {
		return p.compute(ctx, req, in, hist, times, out, &d)
	}
	return p.cached(ctx, hctx, cancel, p.cacheKey(req, hist, times, out), func() (Response, error) { return p.compute(ctx, req, in, hist, times, out, &d) })
}

// ErrUnknownCategory is returned for a category the bundle does not know.
var ErrUnknownCategory = errors.New("the bundle does not know the category")

// category returns the bundle's category of that name, nil for the empty one.
func (p *Pipeline) category(name string) (*bundle.Category, error) {
	in, ok := p.Bundle.Categories[name]
	switch {
	case ok || name == "":
		return in, nil
	case p.Bundle.Categories == nil:
		return nil, fmt.Errorf("%w: %q, version %s, which was built from a list without categories", ErrUnknownCategory, name, p.Bundle.ModelVersion)
	}
	return nil, fmt.Errorf("%w: %q, version %s", ErrUnknownCategory, name, p.Bundle.ModelVersion)
}

// unsold is a list of items out of stock in a bundle's internal IDs, those it
// does not know left out.
type unsold struct {
	list *stock.List
	ids  map[int32]bool
}

// outOfStock returns the list of the items out of stock now, and records in d
// if it may have changed unseen.
func (p *Pipeline) outOfStock(d *degradation) *unsold {
	if p.Stock == nil {
		return &unsold{list: &stock.List{}}
	}
	list, current := p.Stock.List()
	if !current {
		d.add(StockUnavailable, nil)
	}
	out := p.unsold.Load()
	if out == nil || out.list != list {
		out = &unsold{list, map[int32]bool{}}
		for _, id := range internalIDs(p.Bundle, list.Items) {
			out.ids[id] = true
		}
		p.unsold.Store(out)
	}
	return out
}

// excluding returns the internal IDs that an answer must not hold: those of
// out and of the raw IDs that the request names.
func (p *Pipeline) excluding(out *unsold, raws []string) map[int32]bool {
	ids := maps.Clone(out.ids)
	if ids == nil {
		ids = map[int32]bool{}
	}
	for _, id := range internalIDs(p.Bundle, raws) {
		ids[id] = true
	}
	return ids
}

// cached returns the response stored under key or, on a miss, compute's,
// which it stores unless it was degraded. The cache is read
// within rctx, ctx bounded by a budget, which done releases. Requests that
// miss on one key at the same time compute the response once.
func (p *Pipeline) cached(ctx, rctx context.Context, done func(), key cache.Key, compute func() (Response, error)) (Response, error) {
	_, span := tracer.Start(ctx, stageCache)
	resp, ok, cacheErr := p.Cache.Get(rctx, key)
	span.End()
	done()
	if cacheErr != nil {
		if err := ended(ctx, stageCache); err != nil {
			return Response{}, err
		}
	} else if ok {
		resp.Cached = &ok
		return resp, nil
	}
	resp, led, err := p.once(ctx, key, func() (Response, error) {
		resp, err := compute()
		// A cache that could not be read is not written either.
		if err != nil || (cacheErr != nil || len(resp.Degraded) > 0) && !p.cacheDegraded {
			return resp, err
		}
		cctx, cancel := within(ctx, p.Budgets.History)
		defer cancel()
		// A request that ended while writing is no cache failure.
		stored := resp
		stored.Dropped = 0 // a hit ranks nothing
		if err := p.Cache.Put(cctx, key, stored); ctx.Err() == nil {
			resp.CacheErr = err
		}
		return resp, nil
	})
	if err != nil {
		return Response{Cached: new(bool), CacheErr: cacheErr}, err
	}
	if !led {
		// Another request computed the response: its ranking and its
		// errors are counted and logged with that request.
		resp.Dropped, resp.Failures, resp.CacheErr = 0, nil, nil
	}
	resp.Cached = new(bool)
	if cacheErr != nil {
		resp.CacheErr = cacheErr
	}
	return resp, nil
}

// The states of a request in once.
const (
	flightWaiting int32 = iota
	flightStarted       // its compute runs: the request leads
	flightLeft          // it returned before its compute could start
)

// once returns compute's response for key, computed once for the requests
// that ask for it at the same time: the first of them leads and runs
// compute, the others wait for its response, each as long as its own ctx
// allows, and led is false for them. A leader that fails, which it does
// only when its own ctx ends, takes no other request with it: those that
// waited start over, and one of them leads.
func (p *Pipeline) once(ctx context.Context, key cache.Key, compute func() (Response, error)) (resp Response, led bool, err error) {
	if p.noFlight {
		p.joined()
		resp, err := compute()
		return resp, true, err
	}
	for {
		var state atomic.Int32
		ch := p.flight.DoChan(string(key[:]), func() (any, error) {
			if !state.CompareAndSwap(flightWaiting, flightStarted) {
				return nil, ctx.Err()
			}
			return compute()
		})
		p.joined()
		var r singleflight.Result
		select {
		case r = <-ch:
		case <-ctx.Done():
			if state.CompareAndSwap(flightWaiting, flightLeft) {
				return Response{}, false, ended(ctx, stageFlight)
			}
			r = <-ch // a leader waits for what it started (D029)
		}
		led := state.Load() == flightStarted
		if r.Err == nil {
			return r.Val.(Response), led, nil
		}
		if led {
			return Response{}, true, r.Err
		}
		if err := ended(ctx, stageFlight); err != nil {
			return Response{}, false, err
		}
	}
}

// compute answers a request from its history, the items hist at times, with
// items of in alone, without those of out and without the cache. The response holds neither Cached nor CacheErr.
func (p *Pipeline) compute(ctx context.Context, req Request, in *bundle.Category, hist []int32, times []int64, out *unsold, d *degradation) (Response, error) {
	b := p.Bundle
	read, readTimes := p.readable(req.TS, hist, times)
	excluded := p.excluding(out, req.Exclude)
	for _, id := range hist {
		if !in.Has(id) { // as an own item
			excluded[id] = true
		}
	}
	seen := maps.Clone(excluded)
	for _, id := range hist {
		seen[id] = true
	}
	_, span := tracer.Start(ctx, stageEncoder)
	uv, err := p.userVector(ctx, read, d)
	span.End()
	if err != nil {
		return Response{}, err
	}
	rctx, span := tracer.Start(ctx, "retrieval") // the shard searches' calls are its children
	results, cov, err := p.retrieve(rctx, req.TS, in, read, uv, seen, d)
	span.End()
	if err != nil {
		return Response{}, err
	}
	resp := Response{Arm: req.Arm.Name, Ranking: RankedByRetrieval, ModelVersion: b.ModelVersion, Coverage: cov}
	scored := p.retrievalScores(results, uv, seen)
	// Without a history to read the best sellers stay in plain order: nothing
	// here tells one user from another, and the ranker, which learned from users
	// with a history, puts them in a worse one (D101).
	stranger := len(read) == 0
	rk := p.ranker()
	ranks := rk != nil && req.Arm.Mode != experiment.Retrieval && !stranger
	if ranks && len(scored) > 0 {
		kctx, cancel := within(ctx, p.Budgets.Ranker)
		_, span := tracer.Start(ctx, stageRanker)
		err := p.stalled(kctx, stageRanker, -1)
		var ranked []vec.Hit
		var dropped int
		if err == nil {
			ranked, dropped, err = p.rank(kctx, rk, scored, results, req.TS, read, readTimes, uv)
		}
		span.End()
		cancel()
		if err != nil {
			if err := ended(ctx, stageRanker); err != nil {
				return Response{}, err
			}
			d.add(timeoutOr(err, RankerTimeout, RankerError), err)
		} else {
			scored, resp.Dropped, resp.Ranking = ranked, dropped, RankedByRanker
		}
	}
	slices.SortFunc(scored, better)
	var own []vec.Hit
	switch {
	case !req.OwnAuto:
		own = ownItems(hist, excluded, req.Own)
	case b.Own == nil && rk != nil: // nobody bought an item again
	case resp.Ranking == RankedByRanker, ranks && len(scored) == 0: // with nothing new to rank all places are for own items
		own = p.likelyOwn(req, hist, read, times, excluded, uv, results, scored)
	default: // retrieval scores say nothing of how likely an item is
		own = ownItems(hist, excluded, min(req.Own, req.K/2))
	}
	picked := scored[:min(req.K-len(own), len(scored))]
	if results[srcPopular] != nil { // nor would another read answer in time
		picked = p.fillUp(picked, req.K-len(own), req.TS, in, seen)
	}
	resp.Items = make([]Item, 0, len(own)+len(picked))
	for _, h := range own {
		resp.Items = append(resp.Items, Item{ID: b.IDs[h.ID], Score: h.Score, Own: true})
	}
	for _, h := range picked {
		resp.Items = append(resp.Items, Item{ID: b.IDs[h.ID], Score: h.Score})
	}
	resp.Degraded, resp.Failures = d.list(), d.failures
	return resp, nil
}

// fillUp returns picked, or if it holds fewer than k items, picked and
// behind them the next best sellers of in at ts that are not in out, up to k: the
// sources name PopularTop best sellers, all of which can be out (D105). An
// item added scores as a best seller does, or as the last of those before it
// if that is less.
func (p *Pipeline) fillUp(picked []vec.Hit, k int, ts int64, in *bundle.Category, out map[int32]bool) []vec.Hit {
	if len(picked) >= k {
		return picked
	}
	lowest := math.Inf(1)
	for _, h := range picked {
		out[h.ID] = true
		lowest = min(lowest, h.Score)
	}
	for _, h := range p.bestSellers(ts, len(out)+k, in) {
		if len(picked) < k && !out[h.ID] {
			out[h.ID] = true
			picked = append(picked, vec.Hit{ID: h.ID, Score: min(h.Score, lowest)})
		}
	}
	return picked
}

// ownItems returns the n items with the most events in hist, the latest
// first among equals, without those in excluded; an item's score is its
// number of events.
func ownItems(hist []int32, excluded map[int32]bool, n int) []vec.Hit {
	if n == 0 {
		return nil
	}
	events := map[int32]float64{}
	var own []vec.Hit // each item once, the latest first
	for _, id := range slices.Backward(hist) {
		if events[id]++; events[id] == 1 && !excluded[id] {
			own = append(own, vec.Hit{ID: id})
		}
	}
	for i := range own {
		own[i].Score = events[own[i].ID]
	}
	slices.SortStableFunc(own, func(a, b vec.Hit) int { return cmp.Compare(b.Score, a.Score) })
	return own[:min(n, len(own))]
}

// readable returns the entries of hist, with their times if they have any,
// from which a list for their user is made: those of the items that at least
// Crowd users stand behind, in the item's co-occurrence row at ts and in the
// bundle, whose vector and partners of an item were made before the last of
// them came. What only a few bought tells the list's user what those few bought
// beside it (D420). A bundle without the count says it of no item (D422).
func (p *Pipeline) readable(ts int64, hist []int32, times []int64) (read []int32, readTimes []int64) {
	if p.readAll {
		return hist, times
	}
	var live map[int32]bool
	if p.Fresh != nil {
		live = p.Fresh.Behind(hist, ts, Crowd)
	}
	behind := p.Bundle.Behind
	for n, id := range hist {
		if behind != nil && behind[id] >= Crowd && (p.Fresh == nil || live[id]) {
			read = append(read, id)
			if times != nil {
				readTimes = append(readTimes, times[n])
			}
		}
	}
	return read, readTimes
}

// likelyOwn returns the items of hist, without those in excluded, that are
// among the req.K likeliest of them and of ranked, the ranker's candidates,
// best first, and at most req.Own of them (D191). read are the entries of hist
// that the scores may read. Of equals the one bought latest comes first, then
// the lower ID (D350).
func (p *Pipeline) likelyOwn(req Request, hist, read []int32, times []int64, excluded map[int32]bool, uv []float32, results [][]vec.Hit, ranked []vec.Hit) []vec.Hit {
	own := p.Bundle.OwnHits(hist, read, uv, bundle.BestScores(results[srcCooc]), bundle.BestScores(results[srcPopular]), p.recency(req.TS, hist, nil))
	own = slices.DeleteFunc(own, func(h vec.Hit) bool { return excluded[h.ID] })
	last := make(map[int32]int64, len(own))
	for n, id := range hist {
		if last[id] = int64(n); times != nil { // the request's own recent items have no times
			last[id] = times[n]
		}
	}
	slices.SortFunc(own, func(a, b vec.Hit) int {
		return cmp.Or(cmp.Compare(b.Score, a.Score), cmp.Compare(last[b.ID], last[a.ID]), cmp.Compare(a.ID, b.ID))
	})
	n := 0
	for n < min(req.Own, len(own)) && (req.K-n > len(ranked) || own[n].Score > ranked[req.K-n-1].Score) {
		n++
	}
	return own[:n]
}

// cacheKey returns the digest of what a response depends on, given the
// history: the bundle version, the shard settings, the list of the items out
// of stock, the arm, the user, k, own, the exclusions as a set and the history
// items in order, with a table of partners their times too, with the
// stream's state the request time and the window, and the category. Otherwise the request time
// only selects the history. The recent items are used only when the history
// cannot be read, which is never cached.
func (p *Pipeline) cacheKey(req Request, hist []int32, times []int64, out *unsold) cache.Key {
	b := p.bundleKey(out)
	// Gateways that share a cache may run other experiments.
	b = appendStr(appendStr(b, req.Arm.Name), string(req.Arm.Mode))
	b = binary.AppendUvarint(appendStr(b, req.User), uint64(req.K))
	own := uint64(req.Own)
	if req.OwnAuto {
		own += MaxK + 1
	}
	b = binary.AppendUvarint(b, own)
	b = appendSet(b, req.Exclude)
	b = binary.AppendUvarint(b, uint64(len(hist)))
	for _, id := range hist {
		b = binary.LittleEndian.AppendUint32(b, uint32(id))
	}
	if p.Bundle.Partners != nil {
		for _, ts := range times {
			b = binary.AppendVarint(b, ts)
		}
	}
	if p.Fresh != nil { // the stream's state is read at the request time
		b = binary.AppendVarint(binary.AppendVarint(b, req.TS), p.window())
	}
	if req.Category != "" {
		b = appendStr(b, req.Category)
	}
	return sha256.Sum256(b)
}

// bundleKey starts a cache key with the bundle's version, the shards'
// settings, since gateways that share a cache may search with others, and the
// list of the items out of stock, if it holds any.
func (p *Pipeline) bundleKey(out *unsold) []byte {
	b := appendStr(nil, "D420") // before which a gateway's answers read the whole history
	if !p.keyWithoutVersion {
		b = appendStr(b, p.Bundle.ModelVersion)
	}
	b = appendStr(b, fmt.Sprintf("%+v", p.Shards.Config()))
	if out.list.Digest != "" && !p.keyWithoutStock {
		b = appendStr(b, out.list.Digest)
	}
	return b
}

// appendStr appends s to a cache key, its length first.
func appendStr(b []byte, s string) []byte {
	return append(binary.AppendUvarint(b, uint64(len(s))), s...)
}

// appendSet appends raw item IDs to a cache key as a set.
func appendSet(b []byte, raws []string) []byte {
	set := slices.Compact(slices.Sorted(slices.Values(raws)))
	b = binary.AppendUvarint(b, uint64(len(set)))
	for _, raw := range set {
		b = appendStr(b, raw)
	}
	return b
}

// history returns the user's latest MaxRecent stored events before req.TS,
// or those of req.Bought, with req.Now those after it too, or, if they cannot be read within hctx,
// the request's context bounded by the history budget, req.Recent, as the
// bundle's internal IDs, with their times, nil for those of req.Recent, and
// their number: the store holds raw item IDs, and those the bundle does not
// know are counted and left out.
func (p *Pipeline) history(ctx, hctx context.Context, req Request, d *degradation) (known []int32, times []int64, read int, err error) {
	err = p.stalled(hctx, stageHistory, -1)
	var raw []string
	if err == nil {
		ts, store := req.TS, p.History
		if req.Now {
			ts = history.Open(ts)
		}
		if req.Bought != nil {
			store = req.Bought
		}
		raw, times, err = store.Before(hctx, req.User, ts, MaxRecent)
	}
	if err != nil {
		if err := ended(ctx, stageHistory); err != nil {
			return nil, nil, 0, err
		}
		d.add(HistoryUnavailable, err)
		return internalIDs(p.Bundle, req.Recent), nil, len(req.Recent), nil
	}
	known = make([]int32, 0, len(raw))
	for i, r := range raw {
		if id, ok := p.Bundle.Lookup(r); ok {
			times[len(known)] = times[i]
			known = append(known, id)
		}
	}
	return known, times[:len(known)], len(raw), nil
}

// internalIDs maps raw item IDs to b's internal IDs, in order, leaving out
// those b does not know.
func internalIDs(b *bundle.Bundle, raw []string) []int32 {
	out := make([]int32, 0, len(raw))
	for _, r := range raw {
		if id, ok := b.Lookup(r); ok {
			out = append(out, id)
		}
	}
	return out
}

// userVector returns the user vector of hist, or nil if there is none or
// the encoder fails or runs out of time.
func (p *Pipeline) userVector(ctx context.Context, hist []int32, d *degradation) ([]float32, error) {
	ectx, cancel := within(ctx, p.Budgets.Encoder)
	defer cancel()
	err := p.stalled(ectx, stageEncoder, -1)
	var uv []float32
	if err == nil {
		uv, err = p.Bundle.UserVector(ectx, hist)
	}
	if err == nil {
		return uv, nil
	}
	if err := ended(ctx, stageEncoder); err != nil {
		return nil, err
	}
	d.add(timeoutOr(err, EncoderTimeout, EncoderError), err)
	return nil, nil
}

// retrieve runs the retrieval sources in parallel within the retrieval
// budget and returns their hits, in the order of srcVector, srcCooc and
// srcPopular, nil for a source that failed, and the coverage of vector
// retrieval, nil without a user vector. When the stream state's window
// holds no event before ts, the popular items are the bundle's. With a category
// in, each source names items of it alone, as many as of the whole shop: its
// best sellers follow as srcCategory, and srcPopular, whose scores are a
// feature of the ranker, keeps those of the whole shop's that are in it.
func (p *Pipeline) retrieve(ctx context.Context, ts int64, in *bundle.Category, hist []int32, uv []float32, seen map[int32]bool, d *degradation) ([][]vec.Hit, *Coverage, error) {
	rctx, cancel := within(ctx, p.Budgets.Retrieval)
	defer cancel()
	results := make([][]vec.Hit, 4)
	errs := make([]error, 4)
	var shardHits [][]vec.Hit
	var shardErrs []error
	var wg sync.WaitGroup
	if uv != nil {
		wg.Go(func() {
			if in != nil {
				shardHits, shardErrs = p.searchCategory(rctx, uv, in, seen)
			} else {
				shardHits, shardErrs = p.searchShards(rctx, uv, seen)
			}
		})
	}
	wg.Go(func() { results[srcCooc], errs[srcCooc] = p.cooc(rctx, ts, hist) })
	wg.Go(func() { results[srcPopular], errs[srcPopular] = p.popular(rctx, ts, nil) })
	if in != nil {
		wg.Go(func() { results[srcCategory], errs[srcCategory] = p.popular(rctx, ts, in) })
	}
	wg.Wait()
	if err := ended(ctx, "retrieval"); err != nil {
		return nil, nil, err
	}
	for _, s := range []struct {
		src              int
		timeout, failure string
	}{{srcCooc, CoocTimeout, CoocError}, {srcPopular, PopularTimeout, PopularError}, {srcCategory, PopularTimeout, PopularError}} {
		if err := errs[s.src]; err != nil {
			results[s.src] = nil
			d.add(timeoutOr(err, s.timeout, s.failure), err)
		}
	}
	if errs[srcPopular] == nil {
		p.reportEmpty(ts, d)
	}
	if in != nil {
		for _, src := range []int{srcCooc, srcPopular} {
			results[src] = slices.DeleteFunc(results[src], func(h vec.Hit) bool { return !in.Has(h.ID) })
		}
	}
	if uv == nil {
		return results, nil, nil
	}
	hits, cov := gathered(shardHits, shardErrs, d)
	results[srcVector] = hits
	return results, cov, nil
}

// gathered merges the hits of the shards that answered and counts them, and
// records why the others did not; the hits are nil if none did.
func gathered(shardHits [][]vec.Hit, shardErrs []error, d *degradation) ([]vec.Hit, *Coverage) {
	cov := &Coverage{Shards: len(shardErrs)}
	var answered [][]vec.Hit
	var failed []error
	allTimeouts := true
	for i, err := range shardErrs {
		if err != nil {
			failed = append(failed, fmt.Errorf("shard %d: %w", i, err))
			allTimeouts = allTimeouts && errors.Is(err, context.DeadlineExceeded)
			continue
		}
		answered = append(answered, shardHits[i])
	}
	cov.Answered = len(answered)
	reason := ShardsPartial
	if cov.Answered == 0 {
		reason = VectorError
		if allTimeouts {
			reason = VectorTimeout
		}
	}
	for _, err := range failed {
		d.add(reason, err)
	}
	if cov.Answered == 0 {
		return nil, cov
	}
	return shard.Merge(answered, VectorTop), cov
}

// searchShards searches every shard in parallel, each within the shard
// budget, for the VectorTop unseen items closest to uv.
func (p *Pipeline) searchShards(ctx context.Context, uv []float32, seen map[int32]bool) ([][]vec.Hit, []error) {
	n := p.Shards.Config().Shards
	hits, errs := make([][]vec.Hit, n), make([]error, n)
	top := VectorTop
	if p.shardShare {
		top = (VectorTop + n - 1) / n
	}
	var wg sync.WaitGroup
	for i := range n {
		wg.Go(func() {
			sctx, cancel := within(ctx, p.Budgets.Shard)
			defer cancel()
			if errs[i] = p.stalled(sctx, stageVector, i); errs[i] == nil {
				hits[i], errs[i] = p.Shards.Search(sctx, i, uv, top, seen)
			}
		})
	}
	wg.Wait()
	return hits, errs
}

// searchCategory is searchShards for the items of in, which it scans in this
// process: a shard's search leaves out the few items it is sent, and here all
// but a few would be (D307). An item whose vector is zero is among them, so that
// a category of VectorTop items or fewer is ranked as a whole.
func (p *Pipeline) searchCategory(ctx context.Context, uv []float32, in *bundle.Category, seen map[int32]bool) ([][]vec.Hit, []error) {
	ctx, cancel := within(ctx, p.Budgets.Shard)
	defer cancel()
	if err := p.stalled(ctx, stageVector, 0); err != nil {
		return [][]vec.Hit{nil}, []error{err}
	}
	pieces := slices.Collect(slices.Chunk(in.IDs, 2048))
	hits := make([][]vec.Hit, len(pieces))
	var wg sync.WaitGroup
	for i, ids := range pieces {
		wg.Go(func() {
			if ctx.Err() != nil {
				return
			}
			top := vec.NewTop(VectorTop)
			for _, id := range ids {
				if !seen[id] {
					top.Push(vec.Hit{ID: id, Score: vec.Dot(uv, p.Bundle.Vectors.Row(id))})
				}
			}
			hits[i] = top.Hits()
		})
	}
	wg.Wait()
	return [][]vec.Hit{shard.Merge(hits, VectorTop)}, []error{ctx.Err()}
}

// retrievalScores merges the sources' results and drops seen items. A
// candidate's score is its dot product with the user vector, or, without
// one, its best source score.
func (p *Pipeline) retrievalScores(results [][]vec.Hit, uv []float32, seen map[int32]bool) []vec.Hit {
	b := p.Bundle
	if p.scoreBundle != nil {
		b = p.scoreBundle()
	}
	cands := merge(results)
	scored := make([]vec.Hit, 0, len(cands))
	for _, c := range cands {
		s := c.score
		if uv != nil {
			s = vec.Dot(uv, b.Vectors.Row(c.id))
		}
		scored = append(scored, vec.Hit{ID: c.id, Score: s})
	}
	if !p.skipSeenFilter {
		scored = slices.DeleteFunc(scored, func(h vec.Hit) bool { return seen[h.ID] })
	}
	return scored
}

// rank scores the candidates of a request at ts with rk: the
// bundle.RankerRows best by retrieval score, whose scores become rk's; the
// rest are dropped, and their number returned.
func (p *Pipeline) rank(ctx context.Context, rk Ranker, scored []vec.Hit, results [][]vec.Hit, ts int64, hist []int32, times []int64, uv []float32) ([]vec.Hit, int, error) {
	cands := slices.Clone(scored)
	slices.SortFunc(cands, better)
	dropped := max(0, len(cands)-bundle.RankerRows)
	cands = cands[:len(cands)-dropped]
	ids := make([]int32, len(cands))
	for i, c := range cands {
		ids[i] = c.ID
	}
	features := p.Bundle.Features(ids, hist, uv, bundle.BestScores(results[srcCooc]), bundle.BestScores(results[srcPopular]), p.recency(ts, ids, times))
	scores, err := rk.Rank(ctx, features)
	if err != nil {
		return nil, 0, err
	}
	if len(scores) != len(cands) {
		return nil, 0, fmt.Errorf("ranker returned %d scores for %d candidates", len(scores), len(cands))
	}
	for i, s := range scores {
		cands[i].Score = float64(s)
	}
	return cands, dropped, nil
}

// recency returns what the bundle's RecencyFeatures of ids read at ts, and the
// times of the history for its PartnerSum, nil if its ranker takes none.
func (p *Pipeline) recency(ts int64, ids []int32, times []int64) *bundle.Recency {
	if !p.Bundle.Recency() {
		return nil
	}
	recent := p.Fresh.Recent(ids, [2]int64{ts - p.window(), ts - bundle.RecentSpan}, ts)
	// An item's first event is the earlier of its first in the bundle's data
	// and in the state (D081, amended).
	return &bundle.Recency{TS: ts, Times: times, Row: func(id int32) []vec.Hit { return p.Fresh.Row(id, ts, bundle.CoocWidth) },
		Count: func(id int32) int { return recent[id].Counts[0] }, Recent: func(id int32) int { return recent[id].Counts[1] },
		First: func(id int32) (int64, bool) {
			first := recent[id].First
			if p.Bundle.FirstTS != nil {
				first = min(first, p.Bundle.FirstTS[id])
			}
			return first, first < ts
		}}
}

// better orders hits as vec.Better does: the highest score first, ties to
// the lower ID.
func better(a, b vec.Hit) int {
	return cmp.Or(cmp.Compare(b.Score, a.Score), cmp.Compare(a.ID, b.ID))
}

// cooc returns the co-occurrence candidates of hist at time ts
// (bundle.CoocHitsOf), from the stream's state if there is one.
func (p *Pipeline) cooc(ctx context.Context, ts int64, hist []int32) ([]vec.Hit, error) {
	if err := p.stalled(ctx, stageCooc, -1); err != nil {
		return nil, err
	}
	if p.Fresh == nil || p.bundleCooc {
		return p.Bundle.CoocHits(hist), nil
	}
	return bundle.CoocHitsOf(hist, func(id int32) []vec.Hit { return p.Fresh.Row(id, ts, bundle.CoocWidth) }), nil
}

// popular returns the PopularTop best sellers of in at ts (bestSellers).
func (p *Pipeline) popular(ctx context.Context, ts int64, in *bundle.Category) ([]vec.Hit, error) {
	if err := p.stalled(ctx, stagePopular, -1); err != nil {
		return nil, err
	}
	return p.bestSellers(ts, bundle.PopularTop, in), nil
}

// bestSellers returns the at most n items of in that the most customers
// bought: first those that at least Sellers of them bought in the stream
// state's window at ts, if there is one, so that no few customers make the
// list (D107, D421), then those of the bundle's list, then those of in's own.
func (p *Pipeline) bestSellers(ts int64, n int, in *bundle.Category) []vec.Hit {
	lists := [3][]int32{1: p.Bundle.Popular}
	if in != nil {
		lists[2] = in.Best
	}
	if p.Fresh != nil {
		has := in.Has
		if in == nil {
			has = nil // for the list that Best keeps
		}
		lists[0] = p.Fresh.Best(ts, p.window(), n, Sellers, has)
	}
	var ids []int32
	taken := map[int32]bool{}
	for _, list := range lists {
		for _, id := range list {
			if len(ids) == n {
				break
			}
			if !taken[id] && in.Has(id) {
				taken[id] = true
				ids = append(ids, id)
			}
		}
	}
	return bundle.PopularHitsOf(ids, n)
}

// reportEmpty records in d that the stream state's window at ts holds no event,
// if it does not.
func (p *Pipeline) reportEmpty(ts int64, d *degradation) {
	if p.Fresh != nil && len(p.Fresh.BestSellers(ts, p.window(), 1)) == 0 {
		d.add(StreamWindowEmpty, nil)
	}
}

// reportBehind records in d that the stream state lacks events, if it does.
func (p *Pipeline) reportBehind(d *degradation) {
	if p.Fresh != nil && p.FreshBehind != nil && p.FreshBehind() {
		d.add(StreamIncomplete, nil)
	}
}

// window returns the stream state's window: the bundle's, if it names one,
// otherwise FreshWindow.
func (p *Pipeline) window() int64 {
	if s := p.Bundle.Stream; s != nil {
		return s.PopularWindowMS
	}
	return p.FreshWindow
}

// merge returns the union of the sources' hits, each ID once with its best
// source score, ordered by ID.
func merge(results [][]vec.Hit) []candidate {
	top := bundle.BestScores(slices.Concat(results...))
	out := make([]candidate, 0, len(top))
	for id, s := range top {
		out = append(out, candidate{id, s})
	}
	slices.SortFunc(out, func(a, b candidate) int { return cmp.Compare(a.id, b.id) })
	return out
}
