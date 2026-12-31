// Command gateway serves recommendations from one bundle at a time and
// swaps bundles through its admin API (docs/SPEC.md).
package main

import (
	"context"
	"errors"
	"flag"
	"fmt"
	"io/fs"
	"log/slog"
	"net"
	"net/http"
	"os"
	"os/signal"
	"slices"
	"strings"
	"sync"
	"sync/atomic"
	"syscall"
	"time"

	"github.com/prometheus/client_golang/prometheus"
	"google.golang.org/grpc"

	"github.com/sHyanorn/recserve/internal/annshard"
	"github.com/sHyanorn/recserve/internal/api"
	"github.com/sHyanorn/recserve/internal/apitoken"
	"github.com/sHyanorn/recserve/internal/breaker"
	"github.com/sHyanorn/recserve/internal/bundle"
	"github.com/sHyanorn/recserve/internal/cache"
	"github.com/sHyanorn/recserve/internal/dataset"
	"github.com/sHyanorn/recserve/internal/events"
	"github.com/sHyanorn/recserve/internal/experiment"
	"github.com/sHyanorn/recserve/internal/fresh"
	"github.com/sHyanorn/recserve/internal/history"
	"github.com/sHyanorn/recserve/internal/onnx"
	"github.com/sHyanorn/recserve/internal/recommend"
	"github.com/sHyanorn/recserve/internal/shard"
	"github.com/sHyanorn/recserve/internal/stock"
	"github.com/sHyanorn/recserve/internal/tracing"
	"github.com/sHyanorn/recserve/internal/valkeyclient"
)

// defaultAdminAddr keeps the admin API, which has no authentication, on this host.
const defaultAdminAddr = "127.0.0.1:8081"

func main() {
	addr := flag.String("addr", ":8080", "listen address")
	tokenFile := flag.String("api-token-file", "", "file holding the bearer token that POST /v1/recommend, /v1/similar and /v1/events then require, read at start without one trailing newline; empty for none, which leaves them open to anyone who reaches -addr")
	adminAddr := flag.String("admin-addr", defaultAdminAddr, "admin API listen address (POST /v1/admin/swap), without authentication; empty for none")
	shelfAddr := flag.String("shelf-addr", "", "listen address of POST /v1/shelf alone, which may face the internet behind a proxy that terminates TLS; empty for none")
	shelfKeyFile := flag.String("shelf-key-file", "", "file holding the key with which the shop signs the purchases that it sends to POST /v1/shelf, read as -api-token-file is; without it, and for purchases without that signature, the answers are the best sellers")
	dir := flag.String("bundle", "", "bundle directory")
	testSplit := flag.String("test-split", "", "test split file; its first event bounds the bundle's train cutoff")
	preload := flag.String("preload", "", "comma-separated split files whose events are loaded into the history store at start")
	valkeyAddr := flag.String("valkey-addr", "", "Valkey address for the user histories and the result cache; empty keeps them in this process")
	kafkaBrokers := flag.String("kafka-brokers", "", "comma-separated Kafka brokers: /v1/events produces to the events topic; empty makes it write the histories itself")
	eventsTimeout := flag.Duration("events-timeout", api.DefaultEventsTimeout, "time /v1/events waits for its events to be accepted before it answers 503; at least 1s with -kafka-brokers, 0 for none without")
	drain := flag.Duration("drain", 10*time.Second, "time allowed for in-flight requests at shutdown")
	shutdownDelay := flag.Duration("shutdown-delay", 0, "time the gateway goes on answering after SIGTERM, with /readyz at 503, before it stops taking requests: long enough for the load balancers to take it out")
	ortLib := flag.String("ort-lib", "", "ONNX Runtime shared library (libonnxruntime.so.1.31.x), needed by a bundle with an ONNX user encoder or a ranker")
	shards := shard.DefaultConfig
	flag.IntVar(&shards.Shards, "shards", shards.Shards, "in-process shards of the item vectors; with -shard-addrs the number of shards is the number of address groups")
	shardAddrs := flag.String("shard-addrs", "", "annshard replicas that hold the shards, as \"a:9090,b:9090;c:9090,d:9090\": shards separated by ';', a shard's replicas by ','; empty keeps the shards in this process")
	hedgeDelay := flag.Duration("hedge-delay", 2500*time.Microsecond, "with -shard-addrs: time a shard search waits for one replica before it also asks another; 0 never does")
	prepareTimeout := flag.Duration("prepare-timeout", 2*time.Minute, "time the replicas of -shard-addrs get to load and index a bundle version, at start, in a swap and when one is found to lack it; a swap goes on 5 s after a shard's first replica holds it")
	flag.StringVar((*string)(&shards.Mode), "shard-mode", string(shards.Mode), "vector search in each shard: exact or hnsw")
	flag.IntVar(&shards.Ef, "hnsw-ef", shards.Ef, "HNSW search list size, with -shard-mode hnsw")
	budgets := recommend.DefaultBudgets
	flag.DurationVar(&budgets.History, "budget-history", budgets.History, "history lookup budget; 0 for none")
	flag.DurationVar(&budgets.Encoder, "budget-encoder", budgets.Encoder, "user encoder budget; 0 for none")
	flag.DurationVar(&budgets.Retrieval, "budget-retrieval", budgets.Retrieval, "retrieval budget, all sources; 0 for none")
	flag.DurationVar(&budgets.Shard, "budget-shard", budgets.Shard, "budget of each shard search; 0 for none")
	flag.DurationVar(&budgets.Ranker, "budget-ranker", budgets.Ranker, "ranker budget; 0 for none")
	cacheSize := flag.Int("cache-size", 13000, "result cache entries; 0 for no cache. With -valkey-addr the cache is on Valkey, bounded by the server's memory, and this only turns it on or off")
	cacheTTL := flag.Duration("cache-ttl", 5*time.Minute, "result cache time to live, changed by up to 10% either way")
	expName := flag.String("experiment", "", "A/B experiment name, which also salts the users' assignment; empty for none, with every request of a user with a history ranked")
	arms := flag.String("arms", "", "the experiment's arms as name=mode:weight,..., mode ranker or retrieval, weights in percent summing to 100, e.g. control=retrieval:50,treatment=ranker:50; name=mode:weight:own gives the arm's requests at most own places for own items, whatever their own field asks")
	var limits api.Limits
	flag.Float64Var(&limits.Rate, "max-rate", 0, "recommend and similar requests per second this gateway takes, with a burst of one second's worth; beyond it 503. 0 for no limit")
	flag.IntVar(&limits.InFlight, "max-inflight", 0, "recommend and similar requests this gateway serves at a time; beyond it 503. 0 for no limit")
	exposureLog := flag.Bool("exposure-log", false, "write a JSON line to stdout for every answered recommend request: user, arm, ranking, version, items")
	retention := flag.Duration("history-retention", 0, "how long a user's events count, by event time: a request reads its user's latest 500 events in the span before its time, and older events leave the histories and the stream state; set the same on ingest. 0 keeps every event")
	streamScan := flag.Bool("stream-scan", false, "keep the stream state as before D070: each popular list and co-occurrence row read counts and sorts the events, where by default ranked counts are kept as events arrive")
	flag.Parse()
	if *retention < 0 {
		fmt.Fprintln(os.Stderr, "-history-retention must not be negative")
		os.Exit(2)
	}
	exp, err := experiment.Parse(*expName, *arms)
	if err != nil {
		fmt.Fprintln(os.Stderr, "-experiment, -arms:", err)
		os.Exit(2)
	}
	log := slog.New(slog.NewJSONHandler(os.Stderr, nil))
	if err := run(log, *addr, *adminAddr, *shelfAddr, *dir, *testSplit, *preload, *ortLib, *valkeyAddr, *kafkaBrokers, *eventsTimeout, shards, *shardAddrs, *hedgeDelay, *prepareTimeout, budgets, *cacheSize, *cacheTTL, *drain, *shutdownDelay, exp, *exposureLog, *streamScan, *retention, limits, *tokenFile, *shelfKeyFile); err != nil {
		log.Error("gateway stopped", "err", err)
		os.Exit(1)
	}
}

// unread adds to the error of a file that the gateway may not read who must be
// able to: in its image it runs as another user than the file's owner.
func unread(err error) error {
	var file *fs.PathError
	if !errors.As(err, &file) || !errors.Is(file, fs.ErrPermission) {
		return err
	}
	return fmt.Errorf("%w. The gateway runs as user %[2]d, who must be able to read it: chmod 644 the file and chmod 755 its directories, or chown %[2]d the file if it holds a token", err, os.Getuid())
}

func run(log *slog.Logger, addr, adminAddr, shelfAddr, dir, testSplit, preload, ortLib, valkeyAddr, kafkaBrokers string, eventsTimeout time.Duration, shards shard.Config, shardAddrs string, hedgeDelay, prepareTimeout time.Duration, budgets recommend.Budgets, cacheSize int, cacheTTL time.Duration, drain, shutdownDelay time.Duration, exp *experiment.Experiment, exposureLog, streamScan bool, retention time.Duration, limits api.Limits, tokenFile, shelfKeyFile string) (err error) {
	defer func() { err = unread(err) }()
	if dir == "" {
		return errors.New("-bundle is required")
	}
	var token string
	if tokenFile != "" {
		if token, err = apitoken.Read(tokenFile); err != nil {
			return fmt.Errorf("-api-token-file: %w", err)
		}
	}
	var shelfKey string
	if shelfKeyFile != "" {
		if shelfKey, err = apitoken.Read(shelfKeyFile); err != nil {
			return fmt.Errorf("-shelf-key-file: %w", err)
		}
	} else if shelfAddr != "" {
		log.Warn("without -shelf-key-file POST /v1/shelf answers the best sellers alone")
	}
	stopTracing, err := tracing.Start("gateway", log)
	if err != nil {
		return err
	}
	defer stopTracing() // last: the spans of the shutdown go too
	if ortLib != "" {
		if err := onnx.Init(ortLib); err != nil {
			return err
		}
	}
	var opt bundle.Options
	if testSplit != "" {
		rows, err := dataset.Read(testSplit)
		if err != nil {
			return err
		}
		if len(rows) == 0 {
			return errors.New("-test-split is empty")
		}
		opt.FirstTestTS = dataset.FirstTS(rows)
	} else {
		log.Warn("no -test-split: the bundle's train cutoff is not checked")
	}
	store, closeStore, err := openStore(valkeyAddr, retention)
	if err != nil {
		return err
	}
	defer closeStore()
	memory, _ := store.(*history.Memory) // nil with Valkey
	// Without Valkey the gateway starts all the same, and answers without
	// the histories until late has checked and loaded them (D097).
	var late *lateStore
	if v, ok := store.(*history.Valkey); ok {
		err := checkValkey(context.Background(), v, kafkaBrokers != "")
		switch {
		case wrongSetting(err):
			return err
		case err != nil: // no connection, or LOADING while Valkey reads its snapshot
			late = &lateStore{Store: v}
			store = late
			log.Warn("Valkey cannot be read yet: answers report history_unavailable until it can, when -history-retention is checked and the -preload files are loaded into it", "err", err)
		}
	}
	c, closeCache, err := openCache(valkeyAddr, cacheSize, cacheTTL)
	if err != nil {
		return err
	}
	defer closeCache()
	outOfStock, closeStock, err := openStock(valkeyAddr, log)
	if err != nil {
		return err
	}
	defer closeStock()
	var breakerMetrics []prometheus.Collector
	if valkeyAddr != "" {
		store, c, breakerMetrics = guard(store, c, log)
	}
	var replicas [][]string
	if shardAddrs != "" {
		if replicas, err = annshard.ParseAddrs(shardAddrs); err != nil {
			return fmt.Errorf("-shard-addrs: %w", err)
		}
		shards.Shards = len(replicas)
	}
	// The shard client reads the version served from its own goroutines.
	var active atomic.Pointer[recommend.Live]
	serving := func() string {
		live := active.Load()
		if live == nil { // the first bundle is being prepared
			return ""
		}
		return live.Version()
	}
	index, shardMetrics, closeShards, err := openShards(replicas, shards, hedgeDelay, prepareTimeout, serving, log)
	if err != nil {
		return err
	}
	defer closeShards() // after live is closed: no request is searching
	// The first bundle decides whether the gateway keeps the stream state
	// (D062): then it keeps every event, from the preload on, and with
	// Kafka the topic's records stamped since the span before the start
	// that the state needs, the window or, with a retention R, the 2R the
	// feed keeps, or without one since the preload's last event if that is
	// earlier. After the preload it reads them up to the ends it lists
	// then, before it reports ready, or once a broker answers; an event also
	// in the preload is taken once.
	first, err := bundle.ReadManifest(dir)
	if err != nil {
		return fmt.Errorf("bundle %s: %w", dir, err)
	}
	var feed *fresh.Feed
	if first.Stream != nil {
		feed = fresh.NewFeed(retention)
		if streamScan {
			feed = fresh.NewScanFeed(retention)
		}
	}
	var preloadEnd atomic.Int64 // the last event time of the preload files, 0 without any
	var loading sync.Mutex
	load := func(store history.Store, files []string, chunk int) (events int, err error) {
		loading.Lock()
		defer loading.Unlock()
		for _, path := range files {
			n, last, err := preloadHistory(context.Background(), store, feed, path, chunk)
			if err != nil {
				return events, err
			}
			events += n
			preloadEnd.Store(max(preloadEnd.Load(), last))
			log.Info("history preloaded", "file", path, "events", n)
		}
		return events, nil
	}
	var files []string
	if preload != "" {
		files = strings.Split(preload, ",")
	}
	started, stored := store, func() error { return nil }
	switch {
	case late != nil:
		started = nil
	case memory == nil:
		started, stored = inBackground(store)
	}
	if _, err := load(started, files, startChunk); err != nil {
		return err
	}
	var topic *topicReader
	if feed != nil && kafkaBrokers != "" {
		since := catchUpSince(time.Now(), time.Duration(first.Stream.PopularWindowMS)*time.Millisecond, retention, preloadEnd.Load())
		topic = &topicReader{open: func(ctx context.Context) (*events.Tail, error) {
			return events.NewTail(ctx, strings.Split(kafkaBrokers, ","), events.Topic, since, log)
		}}
		defer topic.close() // after the servers have shut down, as follow's stop
		n, err := catchUp(topic, feed)
		switch {
		case errors.Is(err, events.ErrNoBroker):
			log.Warn("no Kafka broker answers: the stream state lacks the events of the topic, and answers report stream_incomplete until it can be read", "brokers", kafkaBrokers, "err", err)
		case err != nil:
			return fmt.Errorf("stream state: %w", err)
		default:
			log.Info("stream events read from the topic", "events", n, "since", since)
		}
	}
	fromBundle := preparer(opt, store, index, budgets, c, feed, retention)
	warnAges := func(b *bundle.Bundle) { warnItemAges(b, log, topic, preloadEnd.Load()) }
	prepare := func(dir string) (*recommend.Pipeline, error) {
		p, err := fromBundle(dir)
		if err != nil {
			return nil, err
		}
		p.Stock = outOfStock
		if p.Bundle.Similar == nil {
			log.Warn("the bundle has no similar.npy, as one built before 0.6.0: /v1/similar answers with the best sellers alone until a new bundle is served", "model_version", p.Bundle.ModelVersion)
		}
		if p.Fresh == nil && p.Bundle.Behind == nil {
			log.Warn("the bundle has neither a stream window nor behind.npy, as one that 0.6.0 or before built without --stream: /v1/recommend answers with the best sellers alone until a new bundle is served", "model_version", p.Bundle.ModelVersion)
		}
		if topic != nil {
			p.FreshBehind = topic.behind
			warnAges(p.Bundle)
		}
		return p, nil
	}
	p, err := prepare(dir)
	if err != nil {
		return err
	}
	lacking := func(b *bundle.Bundle) string {
		switch {
		case testSplit != "": // its events, which the bundle's files hold, come as requests
			return ""
		case retention > 0 && retention < bundle.LastWeek: // part of that week is dropped
			return ""
		case feed != nil:
			return behind(b, feed.Between)
		case memory != nil:
			return behind(b, memory.Between)
		}
		return "" // what Valkey holds is not known here
	}
	if msg := lacking(p.Bundle); msg != "" {
		log.Warn(msg, "model_version", p.Bundle.ModelVersion)
	}
	live := recommend.NewLive(p, log)
	active.Store(live)
	closeLive := true // until serving starts; then shutdown closes it
	defer func() {
		if closeLive {
			err = errors.Join(err, live.Close())
		}
	}()
	if err := stored(); err != nil {
		return err
	}
	producer, closeProducer, err := openProducer(kafkaBrokers, store, eventsTimeout)
	if err != nil {
		return err
	}
	defer closeProducer() // after the servers have shut down
	srv := api.New(live, store, log)
	srv.Register(shardMetrics...)
	srv.Register(breakerMetrics...)
	srv.Register(outOfStock)
	srv.Stock = outOfStock
	if feed != nil {
		log.Info("stream events kept", "events", feed.Len())
		var stop func()
		producer, stop = follow(feed, topic, producer, srv, log, func() {
			if p, release, err := live.Acquire(); err == nil {
				warnAges(p.Bundle)
				release()
			}
		})
		defer stop() // after the servers have shut down
	}
	srv.Behind = lacking
	// In the chunks /v1/events takes, so that an event waits for the state
	// no longer than for one of those.
	srv.Preload = func(files []string) (int, error) { return load(store, files, api.MaxEvents) }
	srv.Prepare, srv.Events, srv.EventsTimeout, srv.Experiment, srv.Limits, srv.Token, srv.Retention, srv.ShelfKey = prepare, producer, eventsTimeout, exp, limits, token, retention, shelfKey
	if exposureLog {
		srv.Exposures = api.NewExposures(os.Stdout)
		srv.Register(srv.Exposures.Collector())
		defer srv.Exposures.Close() // after the servers have shut down
	}
	handler := srv.Handler()
	if tracing.Enabled() {
		handler = tracing.Handler(handler, "/v1/recommend", "/v1/similar", "/v1/events")
	}
	servers := []*http.Server{{Addr: addr, Handler: handler, ReadHeaderTimeout: 5 * time.Second}}
	if adminAddr != "" {
		servers = append(servers, &http.Server{Addr: adminAddr, Handler: srv.AdminHandler(), ReadHeaderTimeout: 5 * time.Second})
	}
	if shelfAddr != "" { // a stranger may hold back a body too
		servers = append(servers, &http.Server{Addr: shelfAddr, Handler: srv.ShelfHandler(), ReadTimeout: 5 * time.Second})
	}

	ctx, stop := signal.NotifyContext(context.Background(), syscall.SIGINT, syscall.SIGTERM)
	defer stop()
	errc := make(chan error, len(servers)+1)
	for _, hs := range servers {
		ln, err := net.Listen("tcp", hs.Addr)
		if err != nil {
			return err
		}
		if hs.Addr == adminAddr && !loopback(ln.Addr()) {
			log.Warn("the admin API listens beyond this host and has no authentication", "addr", ln.Addr().String())
		}
		go func() { errc <- hs.Serve(ln) }()
	}
	if late != nil {
		caughtUp := make(chan struct{})
		go func() {
			defer close(caughtUp)
			if err := late.catchUp(ctx, log, kafkaBrokers != "", files); err != nil {
				errc <- err
			}
		}()
		defer func() {
			stop()
			<-caughtUp
		}()
	}
	srv.SetReady(true)
	log.Info("serving", "addr", addr, "admin_addr", adminAddr, "shelf_addr", shelfAddr, "model_version", p.Bundle.ModelVersion, "newest_event", p.Bundle.NewestEvent(), "items", p.Bundle.ItemCount,
		"shards", shards.Shards, "shard_mode", shards.Mode, "shard_addrs", shardAddrs, "zero_vectors", zeroVectors(p.Bundle),
		"experiment", exp.Name, "ranker", p.Bundle.Ranker != nil)
	var serveErr error
	select {
	case serveErr = <-errc:
	case <-ctx.Done():
	}
	closeLive = false
	return errors.Join(serveErr, shutdown(log, srv, servers, live, shutdownDelay, drain))
}

// shutdown stops the gateway (D045). It reports srv not ready, from when
// each response closes its connection, and goes on answering for delay,
// while the load balancers take it out. Then it shuts the servers
// down, giving requests in flight drain to finish, and closes live.
// Requests still running at the deadline may hold the active bundle, and
// closing it would wait for them without limit, so it then logs a warning
// and returns without closing it.
func shutdown(log *slog.Logger, srv *api.Server, servers []*http.Server, live *recommend.Live, delay, drain time.Duration) error {
	srv.SetReady(false)
	time.Sleep(delay)
	ctx, cancel := context.WithTimeout(context.Background(), drain)
	defer cancel()
	var errs []error
	for _, hs := range servers {
		errs = append(errs, hs.Shutdown(ctx))
	}
	err := errors.Join(errs...)
	if errors.Is(err, context.DeadlineExceeded) {
		log.Warn("requests still running after the drain; exiting without closing the bundle", "drain", drain)
		return err
	}
	return errors.Join(err, live.Close())
}

// openStore returns the history store on the Valkey server at addr, or an
// in-process one if addr is empty, keeping events for retention, and the
// function that closes it. A server that cannot be reached is no error: the
// store's calls then fail until it can.
func openStore(addr string, retention time.Duration) (history.Store, func(), error) {
	if addr == "" {
		return history.NewMemory(retention), func() {}, nil
	}
	c, err := valkeyclient.Open(addr)
	if err != nil {
		return nil, nil, err
	}
	return history.NewValkey(c, retention), c.Close, nil
}

// openCache returns the result cache and the function that closes it: on
// the Valkey server at addr, where every instance shares it, or in this
// process without an address; none if size is 0.
func openCache(addr string, size int, ttl time.Duration) (recommend.Cache, func(), error) {
	switch {
	case size <= 0:
		return nil, func() {}, nil
	case addr == "":
		return cache.New[recommend.Response](size, ttl), func() {}, nil
	}
	c, err := valkeyclient.Open(addr) // a client of its own, as the history store has (D036)
	if err != nil {
		return nil, nil, err
	}
	v, err := cache.NewValkey[recommend.Response](c, ttl)
	if err != nil {
		c.Close()
		return nil, nil, err
	}
	return v, c.Close, nil
}

// openStock returns the list of the items out of stock, on the Valkey server
// at addr or, without an address, in this process, and the function that
// closes it. The list is followed from now on, since the rest of a start can
// take longer than a list read counts as current. If the server cannot be read,
// the answers say so until it can.
func openStock(addr string, log *slog.Logger) (*stock.Stock, func(), error) {
	if addr == "" {
		return stock.New(nil), func() {}, nil
	}
	c, err := valkeyclient.Open(addr) // a client of its own: a long list must not hold up the histories
	if err != nil {
		return nil, nil, err
	}
	s := stock.New(c)
	if err := s.Read(context.Background()); err != nil {
		log.Warn("the list of items out of stock cannot be read yet: answers report stock_unavailable until it can", "err", err)
	}
	ctx, stop := context.WithCancel(context.Background())
	done := make(chan struct{})
	go func() {
		defer close(done)
		s.Follow(ctx, log)
	}()
	return s, func() {
		stop()
		<-done
		c.Close()
	}, nil
}

// guard returns store with its reads, and c with its reads and writes,
// behind one circuit breaker that logs its changes of state, and the
// breaker's metrics.
func guard(store history.Store, c recommend.Cache, log *slog.Logger) (history.Store, recommend.Cache, []prometheus.Collector) {
	b := breaker.New(breaker.Gateway, func(from, to string) {
		log.Warn("valkey circuit breaker", "from", from, "to", to)
	})
	if c != nil {
		c = breaker.Cache[recommend.Response]{Cache: c, Breaker: b}
	}
	return breaker.Store{Store: store, Breaker: b}, c, b.Collectors()
}

// openProducer returns what takes the events of /v1/events, and the
// function that closes it: a producer to the events topic on the brokers,
// or, without brokers, one that writes them to store itself.
func openProducer(brokers string, store history.Store, timeout time.Duration) (events.Producer, func(), error) {
	if brokers == "" {
		return events.Direct{Store: store}, func() {}, nil
	}
	k, err := events.NewKafka(strings.Split(brokers, ","), events.Topic, timeout)
	if err != nil {
		return nil, nil, err
	}
	return k, k.Close, nil
}

// openShards returns the function that puts a bundle's vectors into shards
// by cfg, the metrics of the shard tier and the function that releases what
// it holds: the shards are built in this process or, given replicas,
// prepared on the annshard replicas of every shard, each call within
// timeout, and searched with hedgeDelay. serving returns the version the
// gateway serves, which the replicas are told to keep.
func openShards(replicas [][]string, cfg shard.Config, hedgeDelay, timeout time.Duration, serving func() string, log *slog.Logger) (func(*bundle.Bundle) (recommend.Shards, error), []prometheus.Collector, func(), error) {
	if replicas == nil {
		return func(b *bundle.Bundle) (recommend.Shards, error) {
			s, err := shard.Build(b.Vectors, cfg)
			if err != nil {
				return nil, err
			}
			return s, nil
		}, nil, func() {}, nil
	}
	opt := annshard.Options{Config: cfg, HedgeDelay: hedgeDelay, PrepareTimeout: timeout, Serving: serving, Log: log}
	if tracing.Enabled() {
		opt.Dial = []grpc.DialOption{tracing.ClientOption()}
	}
	client, err := annshard.Dial(replicas, opt)
	if err != nil {
		return nil, nil, nil, err
	}
	return func(b *bundle.Bundle) (recommend.Shards, error) {
		ctx, cancel := context.WithTimeout(context.Background(), timeout)
		defer cancel()
		s, err := client.Prepare(ctx, b.ModelVersion, b.ItemCount)
		if err != nil {
			return nil, err
		}
		return s, nil
	}, client.Collectors(), func() { client.Close() }, nil //nolint:errcheck // the process is stopping
}

// preparer returns the function that loads, verifies and indexes the
// bundle in a directory, for the first bundle and for every swap: the
// checksums, golden cases and train cutoff are checked against opt, and
// index puts the vectors into shards. A bundle that names a stream window
// is served from feed's state for its items (D062), and rejected without
// a feed, with a window longer than the feed's retention, or with another
// retention recorded (D081, amended). With a retention, a bundle whose
// ranker has no window is rejected, as it was trained on whole histories
// (D081, amended). The pipelines share store and cache c, and have budgets.
func preparer(opt bundle.Options, store history.Store, index func(*bundle.Bundle) (recommend.Shards, error), budgets recommend.Budgets, c recommend.Cache, feed *fresh.Feed, retention time.Duration) func(dir string) (*recommend.Pipeline, error) {
	return func(dir string) (*recommend.Pipeline, error) {
		b, err := bundle.Load(dir, opt)
		if errors.Is(err, onnx.ErrNotInitialized) {
			return nil, fmt.Errorf("%w (start with -ort-lib)", err)
		}
		if err != nil {
			return nil, err
		}
		if retention > 0 && b.Ranker != nil && b.Stream == nil {
			return nil, errors.Join(fmt.Errorf("bundle %s has a ranker without a stream window, trained on whole histories, and the gateway runs with -history-retention %v, which shortens them: build it with STREAM and RETENTION", b.ModelVersion, retention), b.Close())
		}
		var state *fresh.State
		var release func()
		if b.Stream != nil {
			if feed == nil {
				return nil, errors.Join(fmt.Errorf("bundle %s names a stream window, and the gateway keeps no stream state: its first bundle named none", b.ModelVersion), b.Close())
			}
			if r := feed.Retention(); r > 0 && b.Stream.PopularWindowMS > r.Milliseconds() {
				return nil, errors.Join(fmt.Errorf("bundle %s's stream window, %d ms, is longer than -history-retention, %v", b.ModelVersion, b.Stream.PopularWindowMS, r), b.Close())
			}
			// Its ranker's features were computed as a gateway with that
			// retention reads histories and pairs.
			if r, built := feed.Retention(), time.Duration(b.Stream.HistoryRetentionMS)*time.Millisecond; built != r {
				return nil, errors.Join(fmt.Errorf("bundle %s was built for -history-retention %v (its stream history_retention_ms), and the gateway runs with -history-retention %v", b.ModelVersion, built, r), b.Close())
			}
			state, release = feed.State(b.SHA256["items.ids"], b.ItemCount, b.Lookup)
			state.CountWindow(time.Now().UnixMilli(), b.Stream.PopularWindowMS) // else the first requests would wait for it (D176)
		}
		s, err := index(b)
		if err != nil {
			if release != nil {
				release()
			}
			return nil, errors.Join(err, b.Close())
		}
		p := recommend.New(b, store, s)
		p.Budgets, p.Cache, p.Fresh, p.Release = budgets, c, state, release
		return p, nil
	}
}

// topicRead is what warnItemAges reads of the Tail of the events topic.
type topicRead interface {
	Whole() bool
	Complete() time.Time
}

// warnItemAges warns of the item ages of a bundle that a gateway which reads
// the events topic serves.
// An item_age counts from the earlier of an item's first event in the
// bundle's data, which first_ts.npy gives up to train_cutoff_ts, and in the
// stream state, which holds the events of the preload files, up to
// preloadEnd, 0 without any, and those of the topic the Tail read (D081,
// amended). Unless the Tail read every record of the topic, the state
// lacks records stamped before its Complete time, whose events are at most
// api.MaxEventLead later than that; an item first seen in one of them after
// the bundle's data and the preload files gets its age from a later event.
// So a bundle whose ranker takes item_age is served with a warning when
// the two end before the latest of those event times.
func warnItemAges(b *bundle.Bundle, log *slog.Logger, read topicRead, preloadEnd int64) {
	if !b.Recency() || read.Whole() {
		return
	}
	end := preloadEnd
	if b.FirstTS != nil {
		end = max(end, b.TrainCutoffTS)
	}
	from := read.Complete()
	if latest := from.UnixMilli() - 1 + api.MaxEventLead.Milliseconds(); end < latest {
		log.Warn("the stream state lacks records of the events topic stamped before complete_from, whose events may be as late as latest_event, after the bundle's data and the preload files: an item first seen in them gets an item_age from a later event",
			"model_version", b.ModelVersion, "data_end", time.UnixMilli(end), "latest_event", time.UnixMilli(latest), "complete_from", from)
	}
}

// follow feeds feed every event served from now on, with its metrics on
// srv, and returns the producer for /v1/events and the function that stops
// it (D062). With a topic it reads every partition, and calls late once it
// has caught up if the start could not (topicReader.run); without, the
// producer adds to feed the events that next has stored.
func follow(feed *fresh.Feed, topic *topicReader, next events.Producer, srv *api.Server, log *slog.Logger, late func()) (events.Producer, func()) {
	taken := prometheus.NewCounterVec(prometheus.CounterOpts{
		Name: "recserve_stream_events_total",
		Help: "Events the stream state took while serving, by result: applied (kept and added to the states), duplicate (taken before) or poison (a record of the events topic that holds no valid event, skipped).",
	}, []string{"result"})
	for _, r := range []string{"applied", "duplicate", "poison"} {
		taken.WithLabelValues(r)
	}
	freshness := prometheus.NewHistogram(prometheus.HistogramOpts{
		Name:    "recserve_stream_freshness_seconds",
		Help:    "Seconds from a gateway's handing an event to the producer to the stream state's holding it, for each event read from the events topic whose record gives that time (D075). The start is the accepting gateway's clock.",
		Buckets: events.FreshnessBuckets,
	})
	srv.Register(taken, freshness)
	take := func(evs []events.Event, poison int) {
		// In the chunks /v1/events takes, so that an event waits for the
		// state no longer than for one of those, also after an outage.
		for evs := range slices.Chunk(evs, api.MaxEvents) {
			added, skipped := feed.Add(events.History(evs)...)
			for _, e := range evs {
				if !e.Accepted.IsZero() {
					freshness.Observe(time.Since(e.Accepted).Seconds())
				}
			}
			taken.WithLabelValues("applied").Add(float64(added))
			taken.WithLabelValues("duplicate").Add(float64(skipped))
		}
		taken.WithLabelValues("poison").Add(float64(poison))
	}
	if topic == nil {
		return feeding{next, take}, func() {}
	}
	srv.Register(prometheus.NewGaugeFunc(prometheus.GaugeOpts{
		Name: "recserve_stream_lag_records",
		Help: "Records of the events topic produced but not yet read and applied to the stream state, as of each partition's last fetch, or of the listing of the topic's ends before its first; NaN before a broker has answered.",
	}, func() float64 { return topic.read(func(t *events.Tail) float64 { return float64(t.Lag()) }) }))
	srv.Register(prometheus.NewGaugeFunc(prometheus.GaugeOpts{
		Name: "recserve_stream_complete_from_timestamp_seconds",
		Help: "Unix time from which the stream state holds every event of the events topic: the time the gateway read the topic from at start, or a later one where Kafka may have deleted records stamped since then, which a warning names (D062); NaN before a broker has answered.",
	}, func() float64 {
		return topic.read(func(t *events.Tail) float64 { return float64(t.Complete().UnixMilli()) / 1000 })
	}))
	srv.Register(prometheus.NewGaugeFunc(prometheus.GaugeOpts{
		Name: "recserve_stream_caught_up",
		Help: "1 once the stream state holds the records that the events topic held at the start, 0 before, as while no broker has answered since the start; the answers then report stream_incomplete (D103).",
	}, func() float64 {
		if topic.behind() {
			return 0
		}
		return 1
	}))
	runCtx, stop := context.WithCancel(context.Background())
	done := make(chan struct{})
	go func() {
		defer close(done)
		topic.run(runCtx, log, take, late)
	}()
	return next, func() {
		stop()
		<-done
	}
}

// feeding is a producer that gives take the events next has taken.
type feeding struct {
	next events.Producer
	take func(evs []events.Event, poison int)
}

// Produce implements events.Producer.
func (f feeding) Produce(ctx context.Context, evs []events.Event) error {
	if err := f.next.Produce(ctx, evs); err != nil {
		return err
	}
	f.take(evs, 0)
	return nil
}

// zeroVectors returns the number of b's items whose vector is zero, which
// the shards leave out.
func zeroVectors(b *bundle.Bundle) int {
	n := 0
	for _, inv := range b.InvNorms[1:] {
		if inv == 0 {
			n++
		}
	}
	return n
}

// loopback reports whether a listener's address is reachable from this
// host only.
func loopback(a net.Addr) bool {
	t, ok := a.(*net.TCPAddr)
	return ok && t.IP.IsLoopback()
}

// catchUpSpan returns how far before its start a gateway that keeps the
// stream state reads the events topic: the bundle's window, or with a
// retention R the 2R its feed keeps, so that an event up to R late still
// pairs with those up to R before it (D062, D081).
func catchUpSpan(window, retention time.Duration) time.Duration {
	if retention > 0 {
		return 2 * retention
	}
	return window
}

// catchUpSince returns the time from which a gateway that keeps the stream
// state reads the events topic at start: catchUpSpan before now or,
// without a retention, where the feed keeps every event, the last event
// time of its preload files if that is earlier, so that after a restart
// its state holds every event since them (D062, amended). preloadEnd is 0
// without preload files.
func catchUpSince(now time.Time, window, retention time.Duration, preloadEnd int64) time.Time {
	since := now.Add(-catchUpSpan(window, retention))
	if retention == 0 && preloadEnd > 0 && preloadEnd < since.UnixMilli() {
		return time.UnixMilli(preloadEnd)
	}
	return since
}

// catchUp gives feed the topic's records up to the end offsets it has now,
// of which it skips the preloaded rows, and returns the number of events they
// held.
func catchUp(topic *topicReader, feed *fresh.Feed) (int, error) {
	n := 0
	err := topic.catchUp(context.Background(), func(evs []events.Event, _ int) {
		feed.Add(events.History(evs)...)
		n += len(evs)
	})
	return n, err
}

// behind says that this gateway holds fewer events of the last week before
// the newest event a bundle was built from than the bundle was built from, or
// returns "". held counts the events the gateway holds after one time up to
// another. The histories then lack events of the export the bundle comes
// from, and customers are recommended what they bought in them (D095).
func behind(b *bundle.Bundle, held func(from, to int64) int) string {
	n := held(b.NewestEventTS-bundle.LastWeek.Milliseconds(), b.NewestEventTS)
	if n >= b.LastWeekEvents {
		return ""
	}
	return fmt.Sprintf("the bundle was built from %d events of the 7 days up to %s, and this gateway holds %d of those days: customers can be recommended what they have just bought; load the files the bundle was built from with POST /v1/admin/preload, and name them in -preload",
		b.LastWeekEvents, time.UnixMilli(b.NewestEventTS).UTC().Format(time.RFC3339), n)
}

// startChunk is how many events of a -preload file are added at a time while
// the gateway does not serve.
const startChunk = 100_000

// waiting is how many appends of startChunk events may wait for the store at a
// start, so that what waits stays small beside the stream state (D335).
const waiting = 8

// queue is a store that takes the events of Append later, in their order.
type queue struct {
	history.Store
	todo chan []history.Event
}

func (q queue) Append(_ context.Context, events []history.Event) error {
	q.todo <- slices.Clone(events) // events is a part of its file's, which would all stay in memory
	return nil
}

// inBackground returns store as a queue, and a function that waits until store
// has taken all of it and returns the first error. At a start Valkey takes the
// -preload files so while the gateway makes the stream state and the bundle
// of them, and it serves once both are done (D324).
func inBackground(store history.Store) (history.Store, func() error) {
	q, done := queue{store, make(chan []history.Event, waiting)}, make(chan error, 1)
	go func() {
		var err error
		for events := range q.todo {
			if err == nil {
				err = store.Append(context.Background(), events)
			}
		}
		done <- err
	}()
	return q, func() error { close(q.todo); return <-done }
}

// preloadHistory appends the events of a split file to store and feed, or
// to one of them if the other is nil, chunk at a time, so that with a
// retention they drop old events as they go. It returns their number and the
// last time.
func preloadHistory(ctx context.Context, store history.Store, feed *fresh.Feed, path string, chunk int) (n int, last int64, err error) {
	rows, err := dataset.Read(path)
	if err != nil {
		return 0, 0, err
	}
	evs := make([]history.Event, len(rows))
	for i, r := range rows {
		evs[i] = history.Event{ID: history.EventID(r.User, r.Item, r.TS), User: r.User, Item: r.Item, TS: r.TS}
		last = max(last, r.TS)
	}
	for evs := range slices.Chunk(evs, chunk) {
		if store != nil {
			if err := store.Append(ctx, evs); err != nil {
				return 0, 0, err
			}
		}
		if feed != nil {
			feed.Add(evs...)
		}
	}
	return len(rows), last, nil
}
