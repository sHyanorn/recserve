package annshard

import (
	"context"
	"crypto/rand"
	"errors"
	"fmt"
	"log/slog"
	"net"
	"strconv"
	"strings"
	"sync"
	"sync/atomic"
	"time"

	"github.com/prometheus/client_golang/prometheus"
	"google.golang.org/grpc"
	"google.golang.org/grpc/backoff"
	"google.golang.org/grpc/codes"
	"google.golang.org/grpc/connectivity"
	"google.golang.org/grpc/credentials/insecure"
	"google.golang.org/grpc/keepalive"
	"google.golang.org/grpc/status"

	"github.com/sHyanorn/recserve/internal/annshard/annshardpb"
	"github.com/sHyanorn/recserve/internal/shard"
	"github.com/sHyanorn/recserve/internal/vec"
)

// ParseAddrs parses the replica addresses of every shard: shards separated
// by ';', a shard's replicas by ','. Each is host:port, as Go's dialer takes
// it (D177): any other would only show as a replica that is never ready.
func ParseAddrs(s string) ([][]string, error) {
	var out [][]string
	for i, group := range strings.Split(s, ";") {
		replicas := strings.Split(group, ",")
		for _, a := range replicas {
			_, port, err := net.SplitHostPort(a)
			if err == nil {
				_, err = net.LookupPort("tcp", port) // takes "", as port 0
			}
			if err != nil || port == "" {
				return nil, fmt.Errorf("shard %d: replica address %q is not host:port, such as annshard-0:9090 or [::1]:9090", i, a)
			}
		}
		out = append(out, replicas)
	}
	return out, nil
}

// Options sets up a Client.
type Options struct {
	// Config is how the replicas split and build a bundle's vectors, and how
	// they are searched; Shards must be the number of address groups.
	Config shard.Config
	// HedgeDelay is how long a search waits for the replica it asked first
	// before it also asks another; 0 never does.
	HedgeDelay time.Duration
	// PrepareTimeout bounds the Prepare a replica is sent when a search
	// finds that it lacks the index; 0 for no bound.
	PrepareTimeout time.Duration
	// Serving returns the bundle version the gateway serves at the moment,
	// "" if none yet. Every Prepare names it as the gateway's claim, which
	// the replica keeps that version for, and is ready while it holds it
	// (D063). nil is none.
	Serving func() string
	Log     *slog.Logger // nil logs nothing
	// Dial holds options added to DialOptions, such as tracing's.
	Dial []grpc.DialOption
}

// catchUpWait is how long a replica that failed to prepare an index it
// lacks is left alone before it is asked again.
const catchUpWait = 5 * time.Second

// prepareGrace is how long Prepare waits for a shard's other replicas once
// one holds the version: replicas build it from the same files, side by
// side. One still preparing then is counted lost, and prepares it in the
// background (D063).
const prepareGrace = 5 * time.Second

// claimEvery is how often a replica with a connection up is sent the version
// served again, so that its claim does not lapse (ClaimLapse).
const claimEvery = 10 * time.Second

// callBuckets bound recserve_shard_search_seconds: every 0.25 ms up to
// 5 ms, where a hedge delay is chosen (D041), then coarser up to the
// retrieval budget and past it.
var callBuckets = append(prometheus.LinearBuckets(0.00025, 0.00025, 20), 0.006, 0.008, 0.010, 0.015, 0.020, 0.030, 0.050, 0.100)

// The hedge budget of a shard, in tenths of a hedge: every search earns
// hedgeEarn, a hedge costs hedgeCost, and at most hedgeMax are kept. Over
// n searches a shard so sends at most hedgeMax/hedgeCost + n/10 hedges.
const (
	hedgeEarn = 1
	hedgeCost = 10
	hedgeMax  = 10 * hedgeCost
)

// The connection settings: gRPC's defaults but for the wait between
// attempts to reach a replica that is down, which would grow to two
// minutes, and for the time an attempt may take, 20 s.
const (
	maxReconnectWait = 5 * time.Second
	connectTimeout   = 5 * time.Second
)

// The keepalive of a connection: when nothing has been read from a replica
// for keepaliveTime, the client pings it, and closes the connection if no
// answer comes within keepaliveTimeout. A replica that has gone silent with
// its connection up, a paused process or a dead network path, so leaves the
// ready replicas within their sum. 10 s is the shortest interval grpc-go
// lets a client ping at.
const (
	keepaliveTime    = 10 * time.Second
	keepaliveTimeout = 3 * time.Second
)

// Outlier detection: once outlierCalls calls in a row to a replica have
// ended at the search's deadline, the replica leaves the selection, and
// every outlierWait one search asks it first, a probe, until it answers.
const (
	outlierCalls = 5
	outlierWait  = time.Second
)

// DialOptions returns the gRPC options Dial connects to a replica with: no
// TLS (D040), and the connection and keepalive settings above. A replica's
// server needs ServerOptions for the keepalive. Dial is the only caller
// outside the tests, which check the keepalive on a connection of their own.
func DialOptions() []grpc.DialOption {
	wait := backoff.DefaultConfig
	wait.MaxDelay = maxReconnectWait
	return []grpc.DialOption{
		grpc.WithTransportCredentials(insecure.NewCredentials()),
		grpc.WithConnectParams(grpc.ConnectParams{Backoff: wait, MinConnectTimeout: connectTimeout}),
		grpc.WithKeepaliveParams(keepalive.ClientParameters{Time: keepaliveTime, Timeout: keepaliveTimeout, PermitWithoutStream: true}),
	}
}

// Client reaches the replicas of every shard. Its connections are opened
// and kept by gRPC, without TLS (D040). A search asks one replica, another
// at once if that one fails, and a second one if the first is slow; a
// replica whose calls keep ending at the deadline is left out (D041).
type Client struct {
	opt       Options
	gateway   string // names this client in every Prepare, until it is closed
	shards    []*group
	hedges    *prometheus.CounterVec
	failovers *prometheus.CounterVec
	calls     *prometheus.HistogramVec
	results   *prometheus.CounterVec
	ejections *prometheus.CounterVec
	ready     *prometheus.GaugeVec

	// Replicas that are preparing an index a search found them to lack.
	ctx      context.Context // ends at Close
	cancel   context.CancelFunc
	mu       sync.Mutex
	closed   bool
	catching map[lacking]bool
	wg       sync.WaitGroup

	claimMu  sync.Mutex
	sequence uint64 // of the last Prepare sent, guarded by claimMu
}

// lacking is an index that a replica was found not to hold.
type lacking struct {
	r       *replica
	version string
	shard   int32
}

// group is the replicas of one shard.
type group struct {
	replicas []*replica
	next     atomic.Uint32 // counts searches, to take the ready replicas in turn

	mu     sync.Mutex // guards tokens and the replicas' outlier detection
	tokens int        // hedge budget
	events uint64     // calls tracked, a clock for the replicas' answers and runs

	hedgeWon, hedgeLost, hedgeDenied prometheus.Counter
	calls                            prometheus.Observer
}

type replica struct {
	addr     string
	conn     *grpc.ClientConn
	rpc      annshardpb.AnnShardClient
	failover prometheus.Counter // searches that went on to the next replica after it failed
	ejected  prometheus.Counter // times it was taken out of the selection
	ready    prometheus.Gauge   // 1 while it is connected and holds the version served

	// Calls to the replica by how they ended.
	answered, failed, deadline, cancelled prometheus.Counter

	// Outlier detection (track), guarded by the group's mu.
	timeouts   int       // calls in a row that ended at the deadline
	runFrom    uint64    // g.events when the first of those calls ended
	answeredAt uint64    // g.events when it last answered
	out        bool      // taken out of the selection
	probeAt    time.Time // while out, when a search may next ask it first
}

// ended counts a call to r that returned err.
func (r *replica) ended(err error) {
	switch {
	case err == nil:
		r.answered.Inc()
	case errors.Is(err, context.DeadlineExceeded):
		r.deadline.Inc()
	case errors.Is(err, context.Canceled):
		r.cancelled.Inc()
	default:
		r.failed.Inc()
	}
}

// modes are the shard modes the replicas build.
var modes = map[shard.Mode]annshardpb.Mode{shard.Exact: annshardpb.Mode_MODE_EXACT, shard.HNSW: annshardpb.Mode_MODE_HNSW}

// Dial returns a client of the replicas at addrs[shard][replica]. It does
// not wait for the connections, which it opens and keeps open: each time
// one is up, the replica is prepared with the version served (watch).
func Dial(addrs [][]string, opt Options) (*Client, error) {
	if opt.Config.Shards != len(addrs) {
		return nil, fmt.Errorf("%d shards configured, replicas of %d", opt.Config.Shards, len(addrs))
	}
	if _, ok := modes[opt.Config.Mode]; !ok {
		return nil, fmt.Errorf("shard mode %q", opt.Config.Mode)
	}
	if opt.Log == nil {
		opt.Log = slog.New(slog.DiscardHandler)
	}
	if opt.Serving == nil {
		opt.Serving = func() string { return "" }
	}
	ctx, cancel := context.WithCancel(context.Background())
	c := &Client{
		opt: opt, gateway: rand.Text(), ctx: ctx, cancel: cancel, catching: map[lacking]bool{},
		hedges: prometheus.NewCounterVec(prometheus.CounterOpts{
			Name: "recserve_shard_hedges_total",
			Help: "Shard searches that were slow enough for a second replica to be asked, by shard and result: won (the second replica answered first), lost, or denied (not asked: the shard's hedge budget was spent).",
		}, []string{"shard", "result"}),
		failovers: prometheus.NewCounterVec(prometheus.CounterOpts{
			Name: "recserve_shard_failovers_total",
			Help: "Shard searches sent to another replica because one failed, by shard and failed replica (its address in -shard-addrs).",
		}, []string{"shard", "replica"}),
		calls: prometheus.NewHistogramVec(prometheus.HistogramOpts{
			Name:    "recserve_shard_search_seconds",
			Help:    "Calls to a shard's replicas, from the send until the call returned, whatever its result, by shard.",
			Buckets: callBuckets,
		}, []string{"shard"}),
		results: prometheus.NewCounterVec(prometheus.CounterOpts{
			Name: "recserve_shard_calls_total",
			Help: "Calls to the replicas by shard, replica (its address in -shard-addrs) and result: answered, failed, deadline (the search's deadline ended it), or cancelled (another replica answered first, or the request was cancelled).",
		}, []string{"shard", "replica", "result"}),
		ejections: prometheus.NewCounterVec(prometheus.CounterOpts{
			Name: "recserve_shard_ejections_total",
			Help: "Times a replica was taken out of its shard's selection because its calls kept ending at the search's deadline, by shard and replica (its address in -shard-addrs).",
		}, []string{"shard", "replica"}),
		ready: prometheus.NewGaugeVec(prometheus.GaugeOpts{
			Name: "recserve_shard_replica_ready",
			Help: "1 while the gateway is connected to the replica and the replica holds the bundle served, else 0, by shard and replica (its address in -shard-addrs).",
		}, []string{"shard", "replica"}),
	}
	for i, replicas := range addrs {
		if len(replicas) == 0 {
			return nil, errors.Join(fmt.Errorf("shard %d has no replica", i), c.Close())
		}
		shard := strconv.Itoa(i)
		g := &group{
			tokens:   hedgeMax,
			hedgeWon: c.hedges.WithLabelValues(shard, "won"), hedgeLost: c.hedges.WithLabelValues(shard, "lost"),
			hedgeDenied: c.hedges.WithLabelValues(shard, "denied"), calls: c.calls.WithLabelValues(shard),
		}
		c.shards = append(c.shards, g)
		for _, addr := range replicas {
			// passthrough leaves the name to each try to connect, which looks it
			// up anew. gRPC's own resolver would look up a name that does not
			// resolve, as a stopped container's, up to two minutes apart (D177).
			conn, err := grpc.NewClient("passthrough:///"+addr, append(DialOptions(), opt.Dial...)...)
			if err != nil {
				return nil, errors.Join(fmt.Errorf("shard %d, replica %s: %w", i, addr, err), c.Close())
			}
			result := func(r string) prometheus.Counter { return c.results.WithLabelValues(shard, addr, r) }
			g.replicas = append(g.replicas, &replica{
				addr: addr, conn: conn, rpc: annshardpb.NewAnnShardClient(conn), failover: c.failovers.WithLabelValues(shard, addr),
				ejected: c.ejections.WithLabelValues(shard, addr), ready: c.ready.WithLabelValues(shard, addr),
				answered: result("answered"), failed: result("failed"), deadline: result("deadline"), cancelled: result("cancelled"),
			})
		}
	}
	for i, g := range c.shards {
		for _, r := range g.replicas {
			c.wg.Go(func() { c.watch(r, i) })
		}
	}
	opt.Log.Info("replicas dialed", "gateway", c.gateway)
	return c, nil
}

// followEvery is how often a replica with a connection up is checked
// against the version the gateway serves.
const followEvery = time.Second

// watch keeps the connection to r, a replica of shard i, open until Close.
// While it is up, it has r prepare the version served whenever r has not
// been prepared with that version on this connection, and after a failure
// asks again for that version catchUpWait later: a replica that restarted,
// was down during a prepare or could not prepare becomes ready without a
// search finding it lacking, and every replica learns of a swap once it is
// active, also one that has just failed to prepare the version before
// (D044). Every claimEvery it asks again also for a version r holds, which
// keeps the gateway's claim alive (D063).
func (c *Client) watch(r *replica, i int) {
	var held string     // the version served that r was prepared with on this connection
	var asked time.Time // when r was last prepared with it
	var failed string   // the version served whose Prepare failed last
	var retry time.Time // the time to ask again for failed
	for {
		st := r.conn.GetState()
		if st != connectivity.Ready {
			held = ""
			r.ready.Set(0)
		}
		switch st {
		case connectivity.Idle:
			r.conn.Connect()
		case connectivity.Ready:
			if v := c.opt.Serving(); v != "" && (v != held || time.Since(asked) >= claimEvery) && (v != failed || !time.Now().Before(retry)) {
				if err := c.prepareOn(r, c.index(v, i)); err == nil {
					held, asked = v, time.Now()
					r.ready.Set(1)
				} else if c.ctx.Err() == nil {
					c.opt.Log.Warn("a replica could not prepare the version served", "replica", r.addr, "version", v, "shard", i, "err", err)
					failed, retry = v, time.Now().Add(catchUpWait)
					r.ready.Set(0)
				}
			}
		}
		ctx, cancel := context.WithTimeout(c.ctx, followEvery)
		r.conn.WaitForStateChange(ctx, st)
		cancel()
		if c.ctx.Err() != nil {
			return
		}
	}
}

// index returns shard i of version as the client's configuration builds it.
func (c *Client) index(version string, i int) *annshardpb.Index {
	cfg := c.opt.Config
	x := &annshardpb.Index{Version: version, Shard: int32(i), Shards: int32(cfg.Shards), Mode: modes[cfg.Mode]}
	if cfg.Mode == shard.HNSW {
		x.HnswM, x.HnswEfConstruction, x.HnswSeed = int32(cfg.HNSW.M), int32(cfg.HNSW.EfConstruction), cfg.HNSW.Seed
	}
	return x
}

// Collectors returns the client's metrics.
func (c *Client) Collectors() []prometheus.Collector {
	return []prometheus.Collector{c.hedges, c.failovers, c.calls, c.results, c.ejections, c.ready}
}

// Close closes the connections; calls in flight fail.
func (c *Client) Close() error {
	c.mu.Lock()
	c.closed = true
	c.mu.Unlock()
	c.cancel()
	c.wg.Wait()
	var errs []error
	for _, g := range c.shards {
		for _, r := range g.replicas {
			errs = append(errs, r.conn.Close())
		}
	}
	return errors.Join(errs...)
}

// Shards is one bundle version on the client's replicas, split and built
// by the client's configuration: every search names that index, and a
// replica answers from it or fails. It implements recommend.Shards.
type Shards struct {
	c       *Client
	items   int                 // the bundle's item count
	indexes []*annshardpb.Index // by shard
}

// Prepare has every replica load version, a bundle of items items, and
// build its shard, and returns the version's shards once every replica's
// call has returned, or prepareGrace after the first replica of each shard
// that holds it, if every shard has a replica that holds it. A replica that
// failed or ran past the wait is logged; it is sent the request again when
// a search finds that it lacks the index (catchUp) and when the gateway
// serves the version (watch). If a shard has no replica that holds the
// version, Prepare fails.
func (c *Client) Prepare(ctx context.Context, version string, items int) (*Shards, error) {
	s := &Shards{c: c, items: items, indexes: make([]*annshardpb.Index, len(c.shards))}
	serving, sequence := c.claim(version)  // the first version, which the gateway serves next
	errs := make([][]error, len(c.shards)) // by shard, then replica
	var wg sync.WaitGroup
	for i, g := range c.shards {
		s.indexes[i] = c.index(version, i)
		req := &annshardpb.PrepareRequest{Index: s.indexes[i], ServingVersion: serving, Gateway: c.gateway, Sequence: sequence}
		wg.Go(func() { errs[i] = prepareShard(ctx, g, req) })
	}
	wg.Wait()
	var failed []error
	for i, g := range c.shards {
		var lacks []error
		for j, err := range errs[i] {
			if err != nil {
				lacks = append(lacks, fmt.Errorf("shard %d, replica %s: %w", i, g.replicas[j].addr, err))
			}
		}
		if len(lacks) == len(g.replicas) {
			failed = append(failed, lacks...)
			continue
		}
		for _, err := range lacks {
			c.opt.Log.Warn("a replica did not prepare the version; the shard's other replicas serve it", "version", version, "err", err)
		}
	}
	if len(failed) > 0 {
		return nil, fmt.Errorf("prepare %s: no replica of a shard holds it: %w", version, errors.Join(failed...))
	}
	return s, nil
}

// errLate is what Prepare reports of a replica whose call had not returned
// prepareGrace after the first of its shard's replicas held the version.
var errLate = fmt.Errorf("still preparing %v after the shard's first replica held the version", prepareGrace)

// prepareShard sends req to every replica of g and returns what each call
// returned, nil for a replica that holds the index. Once one does, the
// others get prepareGrace; a call still running then is cancelled, ended
// before prepareShard returns, and reported as errLate. The replica goes on
// building: a cancelled Prepare does not stop its build (D042).
func prepareShard(ctx context.Context, g *group, req *annshardpb.PrepareRequest) []error {
	ctx, cancel := context.WithCancel(ctx)
	type result struct {
		replica int
		err     error
	}
	done := make(chan result, len(g.replicas))
	var wg sync.WaitGroup
	for j, r := range g.replicas {
		wg.Go(func() {
			_, err := r.rpc.Prepare(ctx, req)
			done <- result{j, err}
		})
	}
	errs := make([]error, len(g.replicas))
	for j := range errs {
		errs[j] = errLate
	}
	var late <-chan time.Time
wait:
	for range g.replicas {
		select {
		case r := <-done:
			errs[r.replica] = r.err
			if r.err == nil && late == nil {
				t := time.NewTimer(prepareGrace)
				defer t.Stop()
				late = t.C
			}
		case <-late:
			break wait
		}
	}
	cancel()
	wg.Wait()
	return errs
}

// claim returns the version the gateway serves, first while it serves none,
// and the sequence number of the Prepare that names it. The two are read
// together, so that a Prepare with a higher number never names an older
// version than one with a lower, whichever sends them (D063).
func (c *Client) claim(first string) (string, uint64) {
	c.claimMu.Lock()
	defer c.claimMu.Unlock()
	c.sequence++
	if v := c.opt.Serving(); v != "" {
		return v, c.sequence
	}
	return first, c.sequence
}

// catchUp has replica r prepare the index x, which a search found it to
// lack, as a replica that was down during a swap or has restarted does. It
// runs in the background, for no request in particular, once at a time per
// replica and index, and after a failure not again for catchUpWait.
func (c *Client) catchUp(r *replica, x *annshardpb.Index) {
	key := lacking{r, x.GetVersion(), x.GetShard()}
	c.mu.Lock()
	defer c.mu.Unlock()
	if c.closed || c.catching[key] {
		return
	}
	c.catching[key] = true
	c.wg.Go(func() {
		if err := c.prepareOn(r, x); err == nil {
			c.opt.Log.Info("a replica prepared an index it lacked", "replica", r.addr, "version", key.version, "shard", key.shard)
		} else if c.ctx.Err() == nil {
			c.opt.Log.Warn("a replica could not prepare an index it lacks", "replica", r.addr, "version", key.version, "shard", key.shard, "err", err)
			select {
			case <-time.After(catchUpWait):
			case <-c.ctx.Done():
			}
		}
		c.mu.Lock()
		delete(c.catching, key)
		c.mu.Unlock()
	})
}

// prepareOn has replica r prepare the index x, telling it the version
// served, within PrepareTimeout.
func (c *Client) prepareOn(r *replica, x *annshardpb.Index) error {
	ctx, cancel := c.ctx, context.CancelFunc(func() {})
	if c.opt.PrepareTimeout > 0 {
		ctx, cancel = context.WithTimeout(ctx, c.opt.PrepareTimeout)
	}
	defer cancel()
	serving, sequence := c.claim("")
	_, err := r.rpc.Prepare(ctx, &annshardpb.PrepareRequest{Index: x, ServingVersion: serving, Gateway: c.gateway, Sequence: sequence})
	return err
}

// Config returns the settings the shards are built and searched with.
func (s *Shards) Config() shard.Config { return s.c.opt.Config }

// order returns the shard's replicas in the order a search asks them: those
// with a ready connection that are in the selection first, a different one
// leading each time, then the others as listed. A replica taken out of the
// selection (track) is among the others, except in a search that probes
// it, which asks it first. A connection gRPC has let go idle is told to
// connect again, since no search would be sent to wake it.
func (g *group) order() []*replica {
	ready := make([]*replica, 0, len(g.replicas))
	var rest []*replica
	var probe *replica
	for _, r := range g.replicas {
		st := r.conn.GetState()
		if st == connectivity.Idle {
			r.conn.Connect()
		}
		switch {
		case st != connectivity.Ready:
			rest = append(rest, r)
		case g.in(r):
			ready = append(ready, r)
		case probe == nil && g.probe(r):
			probe = r
		default:
			rest = append(rest, r)
		}
	}
	if n := uint32(len(ready)); n > 1 {
		lead := int(g.next.Add(1) % n)
		ready = append(ready[lead:len(ready):len(ready)], ready[:lead]...)
	}
	if probe != nil {
		ready = append([]*replica{probe}, ready...)
	}
	return append(ready, rest...)
}

// in reports whether r, one of g's replicas, is in the selection.
func (g *group) in(r *replica) bool {
	g.mu.Lock()
	defer g.mu.Unlock()
	return !r.out
}

// probe reports whether r, one of g's replicas taken out of the selection,
// is due a probe, a search that asks it first: outlierWait after it was
// taken out or last probed. If so, its next probe is due outlierWait later.
func (g *group) probe(r *replica) bool {
	g.mu.Lock()
	defer g.mu.Unlock()
	now := time.Now()
	if !r.out || now.Before(r.probeAt) {
		return false
	}
	r.probeAt = now.Add(outlierWait)
	return true
}

// track counts a call to r, one of g's replicas, that returned err: an
// answer clears r's count and brings it back into the selection, a call
// that the deadline ended counts against it, and a failure, which the
// search takes to the next replica, or a cancellation counts neither way.
// After outlierCalls calls in a row against it, r is taken out of the
// selection, as long as another replica answers in its place (covered).
func (g *group) track(r *replica, err error) {
	g.mu.Lock()
	defer g.mu.Unlock()
	g.events++
	switch {
	case err == nil:
		r.timeouts, r.out, r.answeredAt = 0, false, g.events
	case errors.Is(err, context.DeadlineExceeded):
		if r.timeouts == 0 {
			r.runFrom = g.events
		}
		r.timeouts++
		if !r.out && r.timeouts >= outlierCalls && g.covered(r) {
			r.out, r.probeAt = true, time.Now().Add(outlierWait)
			r.ejected.Inc()
		}
	}
}

// covered reports whether a replica of g other than r has a ready
// connection, is in the selection, has answered since the first call of
// r's run ended at the deadline, and has had no call end at the deadline
// since. When every replica of a shard is slow, none is so taken out, and
// the hedge budget covers the shard. g.mu is held.
func (g *group) covered(r *replica) bool {
	for _, o := range g.replicas {
		if o != r && !o.out && o.timeouts == 0 && o.answeredAt > r.runFrom && o.conn.GetState() == connectivity.Ready {
			return true
		}
	}
	return false
}

// earn adds a search's share of a hedge to the budget.
func (g *group) earn() {
	g.mu.Lock()
	g.tokens = min(g.tokens+hedgeEarn, hedgeMax)
	g.mu.Unlock()
}

// spend takes a hedge out of the budget, if it holds one.
func (g *group) spend() bool {
	g.mu.Lock()
	defer g.mu.Unlock()
	if g.tokens < hedgeCost {
		return false
	}
	g.tokens -= hedgeCost
	return true
}

type answer struct {
	r     *replica
	hits  []vec.Hit
	err   error
	hedge bool
}

// Search returns shard i's k items with the highest inner product with q,
// best first, ties to the lower ID, without the IDs in seen; only those of
// shard i are sent. It asks one replica. If that one fails, it asks the
// next at once, each replica at most once, and one that failed for lack of
// the index is told to prepare it (catchUp). If the first has not answered
// after the hedge delay, it asks one more replica, one that is connected
// and in the selection, as long as the shard's hedge budget allows. The
// first answer wins and the calls still out are cancelled; Search returns
// once all of them have. A call that the deadline or a cancellation ended
// is not tried elsewhere. If no replica answers, the error is that of the
// replicas that failed; it wraps ctx's, as an in-process search's does when
// ctx ends first, only if every call ended by the deadline or a
// cancellation.
func (s *Shards) Search(ctx context.Context, i int, q []float32, k int, seen map[int32]bool) ([]vec.Hit, error) {
	cfg := s.c.opt.Config
	req := &annshardpb.SearchRequest{Index: s.indexes[i], Query: q, K: int32(k), Ef: int32(cfg.Ef)}
	for id := range seen {
		if shard.Of(id, cfg.Shards) == i {
			req.Exclude = append(req.Exclude, id)
		}
	}
	g := s.c.shards[i]
	order := g.order()
	ctx, cancel := context.WithCancel(ctx)
	defer cancel()
	answers := make(chan answer, len(order))
	asked := 0
	ask := func(hedge bool) {
		r := order[asked]
		asked++
		go func() {
			start := time.Now()
			hits, err := r.search(ctx, req, s.items)
			g.calls.Observe(time.Since(start).Seconds())
			r.ended(err)
			g.track(r, err)
			if status.Code(err) == codes.FailedPrecondition {
				s.c.catchUp(r, req.GetIndex())
			}
			answers <- answer{r, hits, err, hedge}
		}()
	}
	g.earn()
	ask(false)
	var hedgeDue <-chan time.Time
	if s.c.opt.HedgeDelay > 0 && len(order) > 1 {
		t := time.NewTimer(s.c.opt.HedgeDelay)
		defer t.Stop()
		hedgeDue = t.C
	}
	hedged := false
	var failed, ended []error
	for returned := 0; returned < asked; {
		select {
		case a := <-answers:
			returned++
			if a.err == nil {
				cancel()
				for ; returned < asked; returned++ {
					<-answers
				}
				switch {
				case a.hedge:
					g.hedgeWon.Inc()
				case hedged:
					g.hedgeLost.Inc()
				}
				return a.hits, nil
			}
			if errors.Is(a.err, context.DeadlineExceeded) || errors.Is(a.err, context.Canceled) {
				ended = append(ended, a.err)
				continue
			}
			failed = append(failed, a.err)
			if asked < len(order) && ctx.Err() == nil {
				a.r.failover.Inc()
				ask(false)
			}
		case <-hedgeDue:
			hedgeDue = nil
			switch {
			case asked == len(order) || order[asked].conn.GetState() != connectivity.Ready || !g.in(order[asked]):
			case !g.spend():
				g.hedgeDenied.Inc()
			default:
				hedged = true
				ask(true)
			}
		}
	}
	if hedged {
		g.hedgeLost.Inc()
	}
	// A replica's failure is not to pass for a timeout because another
	// replica then ran out of time: the caller logs failures only (D029).
	if len(failed) > 0 {
		return nil, errors.Join(failed...)
	}
	return nil, errors.Join(ended...)
}

// search runs one search on the replica. An answer that holds an ID
// outside 1 to items is a failure: the replica was given other vectors
// under the version's name (D040), and the gateway has no such row.
func (r *replica) search(ctx context.Context, req *annshardpb.SearchRequest, items int) ([]vec.Hit, error) {
	resp, err := r.rpc.Search(ctx, req)
	if err != nil {
		return nil, fmt.Errorf("replica %s: %w", r.addr, contextError(err))
	}
	if len(resp.GetScores()) != len(resp.GetIds()) {
		return nil, fmt.Errorf("replica %s: %d IDs with %d scores", r.addr, len(resp.GetIds()), len(resp.GetScores()))
	}
	hits := make([]vec.Hit, len(resp.GetIds()))
	for j, id := range resp.GetIds() {
		if id < 1 || int(id) > items {
			return nil, fmt.Errorf("replica %s: returned item %d, version %s holds 1 to %d", r.addr, id, req.GetIndex().GetVersion(), items)
		}
		hits[j] = vec.Hit{ID: id, Score: resp.GetScores()[j]}
	}
	return hits, nil
}

// contextError makes a call's end by deadline or cancellation, which gRPC
// reports as a status, wrap the context error it stands for, so that
// callers tell a timeout from a failure as they do for work in process.
func contextError(err error) error {
	switch status.Code(err) {
	case codes.DeadlineExceeded:
		return fmt.Errorf("%w: %w", context.DeadlineExceeded, err)
	case codes.Canceled:
		return fmt.Errorf("%w: %w", context.Canceled, err)
	}
	return err
}
