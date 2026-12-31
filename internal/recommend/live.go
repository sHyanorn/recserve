package recommend

import (
	"context"
	"errors"
	"fmt"
	"log/slog"
	"strings"
	"sync"
	"sync/atomic"
	"time"

	"github.com/sHyanorn/recserve/internal/bundle"
)

// Errors of a swap that leave the active version in place.
var (
	// ErrSwapInProgress is returned while another swap runs.
	ErrSwapInProgress = errors.New("a swap is in progress")
	// ErrActive is returned for a bundle whose version is already active.
	ErrActive = errors.New("bundle version is already active")
	// ErrLiveClosed is returned after Close.
	ErrLiveClosed = errors.New("no active bundle: closed")
)

// DrainWarnEvery is how often a swap that waits for requests on the
// previous version logs that it is still waiting.
const DrainWarnEvery = 5 * time.Second

// Live serves requests from the active pipeline and replaces it in two
// phases (docs/SPEC.md §4, D031): a new pipeline is prepared and verified
// while the active one serves, then activated by one atomic store. Each
// request holds the pipeline it started on until it returns, and a
// pipeline's bundle is closed only once no request holds it.
type Live struct {
	log       *slog.Logger
	warnEvery time.Duration // DrainWarnEvery, shorter in tests
	cur       atomic.Pointer[version]
	swapMu    sync.Mutex

	releaseEarly bool // test only: the broken variant that does not hold a version during a request
	// draining, test only, is called when a swap starts waiting for the
	// requests that hold the previous version, with their number.
	draining func(held int64)
}

// version is one pipeline and the references to it: one per request that
// holds it, plus one while it is active.
type version struct {
	p    *Pipeline
	refs atomic.Int64
	free chan struct{} // closed when refs reaches zero
}

func newVersion(p *Pipeline) *version {
	v := &version{p: p, free: make(chan struct{})}
	v.refs.Store(1)
	return v
}

func (v *version) release() {
	if v.refs.Add(-1) == 0 {
		close(v.free)
	}
}

// NewLive returns a Live serving p.
func NewLive(p *Pipeline, log *slog.Logger) *Live {
	l := &Live{log: log, warnEvery: DrainWarnEvery}
	l.cur.Store(newVersion(p))
	return l
}

// Acquire returns the active pipeline and the function that releases it.
// The pipeline and its bundle stay usable until it is released, also if
// another is activated meanwhile.
func (l *Live) Acquire() (*Pipeline, func(), error) {
	for {
		v := l.cur.Load()
		if v == nil {
			return nil, nil, ErrLiveClosed
		}
		// A version whose count is zero has been retired and may be closed;
		// the pointer already names its successor, so load again.
		n := v.refs.Load()
		if n > 0 && v.refs.CompareAndSwap(n, n+1) {
			if l.releaseEarly {
				v.release()
				return v.p, func() {}, nil
			}
			return v.p, v.release, nil
		}
	}
}

// Recommend answers req from the pipeline active when it starts.
func (l *Live) Recommend(ctx context.Context, req Request) (Response, error) {
	p, release, err := l.Acquire()
	if err != nil {
		return Response{}, err
	}
	defer release()
	return p.Recommend(ctx, req)
}

// Similar answers req from the pipeline active when it starts.
func (l *Live) Similar(ctx context.Context, req SimilarRequest) (Response, error) {
	p, release, err := l.Acquire()
	if err != nil {
		return Response{}, err
	}
	defer release()
	return p.Similar(ctx, req)
}

// Version returns the active bundle's version, or "" after Close.
func (l *Live) Version() string {
	if v := l.cur.Load(); v != nil {
		return v.p.Bundle.ModelVersion
	}
	return ""
}

// SwapResult describes a completed swap.
type SwapResult struct {
	Version  string        // the version now active
	Previous string        // the version it replaced
	Items    int           // the new bundle's items
	OldItems int           // the previous bundle's items
	Missing  int           // items of the previous bundle that the new one does not hold
	Newest   string        // the date of the newest event the new bundle was built from, "" if it does not say
	Warning  string        // that the new bundle's data ends before the previous one's or lacks events or most items of it, or ""
	Prepare  time.Duration // loading, verifying and indexing the new bundle
	Drain    time.Duration // from activation until the previous bundle was closed
}

// Swap replaces the active pipeline with the one prepare returns. prepare
// loads and verifies a bundle and builds its index while the active
// pipeline serves; if it fails, or its bundle's version is already active,
// the new bundle is closed and the active pipeline stays. The new bundle
// may hold other items: histories are stored by raw item ID. Otherwise the new pipeline is activated,
// and Swap waits for the requests that hold the previous one, then closes
// its bundle. The wait has no limit, since a bundle in use must not be
// closed; it is logged every DrainWarnEvery. One swap runs at a time;
// another returns ErrSwapInProgress.
func (l *Live) Swap(prepare func() (*Pipeline, error)) (SwapResult, error) {
	if !l.swapMu.TryLock() {
		return SwapResult{}, ErrSwapInProgress
	}
	defer l.swapMu.Unlock()
	old := l.cur.Load()
	if old == nil {
		return SwapResult{}, ErrLiveClosed
	}
	start := time.Now()
	p, err := prepare()
	if err != nil {
		return SwapResult{}, fmt.Errorf("prepare: %w", err)
	}
	ob, nb := old.p.Bundle, p.Bundle
	if nb.ModelVersion == ob.ModelVersion {
		return SwapResult{}, errors.Join(fmt.Errorf("%w: %s", ErrActive, nb.ModelVersion), p.Close())
	}
	res := SwapResult{Version: nb.ModelVersion, Previous: ob.ModelVersion, Items: nb.ItemCount, OldItems: ob.ItemCount, Newest: nb.NewestEvent(), Prepare: time.Since(start)}
	var warnings []string
	// An export without seconds ends up to a minute before the events that it holds (D334).
	if nb.NewestEventTS > 0 && nb.NewestEventTS <= ob.NewestEventTS-time.Minute.Milliseconds() {
		warnings = append(warnings, fmt.Sprintf("the bundle's data ends at %s, before that of the bundle it replaces, which ends at %s: unless you are going back on purpose, its export is an old one or was cut short, so swap back to version %s",
			nb.NewestEvent(), ob.NewestEvent(), ob.ModelVersion))
	}
	if w := lacking(ob.Manifest, nb.Manifest); w != "" {
		warnings = append(warnings, w)
	}
	for _, raw := range ob.IDs[1:] { // 0 is padding
		if _, ok := nb.Lookup(raw); !ok {
			res.Missing++
		}
	}
	// Items that the list for sale has left out since are in the export as before (D174).
	if delisted := max(0, nb.UnlistedItems-ob.UnlistedItems); 2*(res.Missing-delisted) > res.OldItems {
		warnings = append(warnings, fmt.Sprintf("the bundle lacks %d of the %d items of the bundle it replaces: does its export write the item IDs another way? Unless you are going back or changed the items on purpose, swap back to version %s",
			res.Missing, res.OldItems, ob.ModelVersion))
	}
	res.Warning = strings.Join(warnings, "; ")
	activated := time.Now()
	l.cur.Store(newVersion(p))
	if err := l.retire(old); err != nil {
		l.log.Error("closing the previous bundle failed", "version", ob.ModelVersion, "err", err)
	}
	res.Drain = time.Since(activated)
	return res, nil
}

// lacking says that the export of the bundle is has under 90% of the events of that of the
// bundle was, which it replaces, or that its data begins later by more than a
// day over what its end moved, as after an export that lost its older half; an
// export of the last twelve months begins later by what its end moved. It
// returns "" if neither holds or either bundle does not say (D155).
func lacking(was, is bundle.Manifest) string {
	if was.EventCount == 0 || is.EventCount == 0 {
		return ""
	}
	var found []string
	if is.EventCount*10 < was.EventCount*9 {
		found = append(found, fmt.Sprintf("the bundle was built from an export of %d events, %d%% of the %d of the bundle it replaces",
			is.EventCount, is.EventCount*100/was.EventCount, was.EventCount))
	}
	if moved := max(0, is.NewestEventTS-was.NewestEventTS); is.OldestEventTS-was.OldestEventTS > moved+(24*time.Hour).Milliseconds() {
		data := "the bundle's"
		if found != nil {
			data = "its"
		}
		found = append(found, fmt.Sprintf("%s data begins at %s, that of the bundle it replaces at %s", data, is.OldestEvent(), was.OldestEvent()))
	}
	if found == nil {
		return ""
	}
	return fmt.Sprintf("%s: unless you are going back or left orders out on purpose, its export lacks some, so swap back to version %s and export them all",
		strings.Join(found, ", and "), was.ModelVersion)
}

// retire drops the active reference to v, which is no longer active, waits
// until no request holds it and closes it.
func (l *Live) retire(v *version) error {
	start := time.Now()
	v.release()
	if held := v.refs.Load(); held > 0 && l.draining != nil {
		l.draining(held)
	}
	tick := time.NewTicker(l.warnEvery)
	defer tick.Stop()
	for {
		select {
		case <-v.free:
			return v.p.Close()
		case <-tick.C:
			l.log.Warn("waiting for requests on the previous bundle before closing it",
				"version", v.p.Bundle.ModelVersion, "requests", v.refs.Load(), "waited", time.Since(start))
		}
	}
}

// Close waits for a running swap and for the requests on the active
// pipeline, then closes its bundle. Later requests fail with ErrLiveClosed.
func (l *Live) Close() error {
	l.swapMu.Lock()
	defer l.swapMu.Unlock()
	v := l.cur.Swap(nil)
	if v == nil {
		return nil
	}
	return l.retire(v)
}
