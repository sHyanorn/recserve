package main

import (
	"bytes"
	"compress/gzip"
	"context"
	"fmt"
	"io"
	"log/slog"
	"math"
	"net"
	"net/http"
	"net/http/httptest"
	"os"
	"path/filepath"
	"slices"
	"strconv"
	"strings"
	"syscall"
	"testing"
	"time"

	"github.com/twmb/franz-go/pkg/kerr"
	"github.com/twmb/franz-go/pkg/kfake"
	"github.com/twmb/franz-go/pkg/kgo"
	"github.com/twmb/franz-go/pkg/kmsg"

	"github.com/sHyanorn/recserve/internal/api"
	"github.com/sHyanorn/recserve/internal/bundle"
	"github.com/sHyanorn/recserve/internal/bundle/bundletest"
	"github.com/sHyanorn/recserve/internal/events"
	"github.com/sHyanorn/recserve/internal/experiment"
	"github.com/sHyanorn/recserve/internal/fresh"
	"github.com/sHyanorn/recserve/internal/history"
	"github.com/sHyanorn/recserve/internal/infratest"
	"github.com/sHyanorn/recserve/internal/npy"
	"github.com/sHyanorn/recserve/internal/onnx"
	"github.com/sHyanorn/recserve/internal/onnx/onnxtest"
	"github.com/sHyanorn/recserve/internal/recommend"
	"github.com/sHyanorn/recserve/internal/shard"
	"github.com/sHyanorn/recserve/internal/vec"
)

// withWindow gives a test bundle a stream window of 1,000 ms.
func withWindow(_ map[string][]byte, m map[string]any) {
	m["stream"] = map[string]any{"popular_window_ms": 1000}
}

func otherItems(f map[string][]byte, _ map[string]any) {
	f["items.ids"] = []byte(strings.Replace(string(f["items.ids"]), "item12\n", "itemX\n", 1))
}

func ev(user, item string, ts int64) history.Event {
	return events.Event{UserID: user, ItemID: item, TS: ts, Kind: "rating"}.History()
}

// sold returns an event on each item, from ts on, of each of so many customers
// that the items are best sellers and that a history is read by them.
func sold(ts int64, items ...string) []history.Event {
	var evs []history.Event
	for n := range recommend.Crowd {
		for i, item := range items {
			evs = append(evs, ev(fmt.Sprint("c", n), item, ts+int64(i)))
		}
	}
	return evs
}

// The preparer serves a bundle with a window from the feed's state for its
// items: bundles with the same items share one, a bundle with other items
// has its own, built from every event kept, and one without a window has
// none. Each later event reaches every state held, and a state is no
// longer fed once the pipelines holding it are closed. Without a feed, or
// with a feed whose retention is shorter than the window, a bundle with a
// window is rejected.
func TestPreparerStreamState(t *testing.T) {
	ctx := context.Background()
	feed := fresh.NewFeed(0)
	feed.Add(ev("u", "item2", 1), ev("u", "item5", 2))
	prepare := preparer(bundle.Options{}, history.NewMemory(0), localShards(t), recommend.Budgets{}, nil, feed, 0)
	pipelines := map[string]*recommend.Pipeline{}
	for name, dir := range map[string]string{
		"a":     bundletest.Write(t, withWindow),
		"a2":    bundletest.Write(t, bundletest.Variant(t, 1), withWindow),
		"other": bundletest.Write(t, withWindow, otherItems),
		"plain": bundletest.Write(t),
	} {
		p, err := prepare(dir)
		if err != nil {
			t.Fatalf("%s: %v", name, err)
		}
		pipelines[name] = p
	}
	a, a2, other, plain := pipelines["a"], pipelines["a2"], pipelines["other"], pipelines["plain"]
	if a.Fresh == nil || a.Fresh != a2.Fresh || other.Fresh == nil || other.Fresh == a.Fresh || plain.Fresh != nil {
		t.Fatal("states not shared by the same items, shared by other items, or given to a bundle without a window")
	}
	if !slices.Equal(a.Fresh.Row(5, 3, 5), []vec.Hit{{ID: 2, Score: 1}}) || !slices.Equal(other.Fresh.Row(5, 3, 5), []vec.Hit{{ID: 2, Score: 1}}) {
		t.Fatal("a state does not hold the events kept before it was built")
	}
	if resp, err := a.Recommend(ctx, recommend.Request{User: "w", K: 3, TS: 10}); err != nil || len(resp.Items) == 0 {
		t.Fatalf("recommend from the state: %+v %v", resp, err)
	}
	feed.Add(ev("v", "item7", 3))
	if a.Fresh.Count(7, 0, 4) != 1 || other.Fresh.Count(7, 0, 4) != 1 {
		t.Fatal("an event did not reach every state held")
	}
	if err := other.Close(); err != nil {
		t.Fatal(err)
	}
	feed.Add(ev("v", "item8", 4))
	if other.Fresh.Count(8, 0, 5) != 0 || a.Fresh.Count(8, 0, 5) != 1 {
		t.Fatal("a closed pipeline's state is still fed, or a held one is not")
	}
	for _, p := range []*recommend.Pipeline{a, a2, plain} {
		if err := p.Close(); err != nil {
			t.Fatal(err)
		}
	}
	if _, err := preparer(bundle.Options{}, history.NewMemory(0), localShards(t), recommend.Budgets{}, nil, nil, 0)(bundletest.Write(t, withWindow)); err == nil || !strings.Contains(err.Error(), "keeps no stream state") {
		t.Fatalf("a bundle with a window without a feed: %v", err)
	}
	short := fresh.NewFeed(time.Millisecond)
	if _, err := preparer(bundle.Options{}, history.NewMemory(0), localShards(t), recommend.Budgets{}, nil, short, time.Millisecond)(bundletest.Write(t, withWindow)); err == nil || !strings.Contains(err.Error(), "longer than -history-retention") {
		t.Fatalf("a bundle with a window longer than the feed's retention: %v", err)
	}
}

// A gateway refuses a bundle with a stream window built for another
// -history-retention, at start and at a swap, naming both values and the
// flag: its ranker would be served histories and co-occurrence rows other
// than those it was trained on (D081, amended).
func TestRefusesAnotherRetention(t *testing.T) {
	withRetention := func(ms int64) func(map[string][]byte, map[string]any) {
		return func(_ map[string][]byte, m map[string]any) {
			m["stream"] = map[string]any{"popular_window_ms": 1000, "history_retention_ms": ms}
		}
	}
	hour := time.Hour.Milliseconds()
	log := slog.New(slog.NewTextHandler(io.Discard, nil))
	for _, c := range []struct {
		name      string
		edit      func(map[string][]byte, map[string]any)
		retention time.Duration
		want      string
	}{
		{"built without, run with 1h", withWindow, time.Hour, "built for -history-retention 0s (its stream history_retention_ms), and the gateway runs with -history-retention 1h0m0s"},
		{"built with 1h, run without", withRetention(hour), 0, "built for -history-retention 1h0m0s (its stream history_retention_ms), and the gateway runs with -history-retention 0s"},
	} {
		t.Run("start: "+c.name, func(t *testing.T) {
			done := make(chan error, 1)
			go func() {
				done <- run(log, "127.0.0.1:0", "", "", bundletest.Write(t, c.edit), "", "", "", "", "", 2*time.Second, shard.DefaultConfig, "", 0, time.Minute,
					recommend.Budgets{}, 0, time.Minute, 0, 0, experiment.None(), false, false, c.retention, api.Limits{}, "", "")
			}()
			select {
			case err := <-done:
				if err == nil || !strings.Contains(err.Error(), c.want) {
					t.Fatalf("exited: %v, want %q", err, c.want)
				}
			case <-time.After(20 * time.Second):
				if err := syscall.Kill(os.Getpid(), syscall.SIGTERM); err != nil {
					t.Fatal(err)
				}
				t.Fatalf("serving 20 s after its start (then %v), want an exit with %q", <-done, c.want)
			}
		})
	}
	t.Run("swap", func(t *testing.T) {
		store := history.NewMemory(time.Hour)
		prepare := preparer(bundle.Options{}, store, localShards(t), recommend.Budgets{}, nil, fresh.NewFeed(time.Hour), time.Hour)
		p, err := prepare(bundletest.Write(t, withRetention(hour)))
		if err != nil {
			t.Fatal(err)
		}
		live := recommend.NewLive(p, log)
		t.Cleanup(func() {
			if err := live.Close(); err != nil {
				t.Error(err)
			}
		})
		srv := api.New(live, store, log)
		srv.Prepare = prepare
		admin := httptest.NewServer(srv.AdminHandler())
		t.Cleanup(admin.Close)
		body := fmt.Sprintf(`{"bundle":%q}`, bundletest.Write(t, bundletest.Variant(t, 1), withRetention(2*hour)))
		code, out := post(t, admin.URL+"/v1/admin/swap", body)
		want := "built for -history-retention 2h0m0s (its stream history_retention_ms), and the gateway runs with -history-retention 1h0m0s"
		if got, _ := out["error"].(string); code != http.StatusUnprocessableEntity || !strings.Contains(got, want) {
			t.Fatalf("swap: %d %v, want 422 with %q", code, out, want)
		}
	})
}

// A gateway with -history-retention refuses a bundle whose ranker has no
// stream window, at start and at a swap, naming the bundle and the flag:
// build.py trained that ranker on whole histories, which the retention
// shortens. Without the flag the bundle is served (D081, amended).
func TestRefusesAWholeHistoryRanker(t *testing.T) {
	if err := onnx.Init(onnxtest.Lib(t)); err != nil {
		t.Fatal(err)
	}
	dir := bundletest.Write(t, func(f map[string][]byte, m map[string]any) {
		f["ranker.onnx"], f["golden.jsonl"] = onnxtest.Model(t, "linear_ranker.onnx"), onnxtest.Model(t, "ranker_golden.jsonl")
		m["ranker_features"] = bundle.RankerFeatures
	})
	want := fmt.Sprintf("bundle %s has a ranker without a stream window, trained on whole histories, and the gateway runs with -history-retention 1h0m0s", bundletest.VersionOf(t, dir))
	done := make(chan error, 1)
	go func() {
		done <- run(slog.New(slog.NewTextHandler(io.Discard, nil)), "127.0.0.1:0", "", "", dir, "", "", "", "", "", 2*time.Second, shard.DefaultConfig, "", 0, time.Minute,
			recommend.Budgets{}, 0, time.Minute, 0, 0, experiment.None(), false, false, time.Hour, api.Limits{}, "", "")
	}()
	select {
	case err := <-done:
		if err == nil || !strings.Contains(err.Error(), want) {
			t.Fatalf("exited: %v, want %q", err, want)
		}
	case <-time.After(20 * time.Second):
		if err := syscall.Kill(os.Getpid(), syscall.SIGTERM); err != nil {
			t.Fatal(err)
		}
		t.Fatalf("serving 20 s after its start (then %v), want an exit with %q", <-done, want)
	}
	if _, err := preparer(bundle.Options{}, history.NewMemory(0), localShards(t), recommend.Budgets{}, nil, nil, time.Hour)(dir); err == nil || !strings.Contains(err.Error(), want) {
		t.Fatalf("swap: %v, want %q", err, want)
	}
	p, err := preparer(bundle.Options{}, history.NewMemory(0), localShards(t), recommend.Budgets{}, nil, nil, 0)(dir)
	if err != nil {
		t.Fatalf("without a retention: %v", err)
	}
	if err := p.Close(); err != nil {
		t.Fatal(err)
	}
}

// topicReadAt is a topicRead.
type topicReadAt struct {
	whole    bool
	complete time.Time
}

func (r topicReadAt) Whole() bool         { return r.whole }
func (r topicReadAt) Complete() time.Time { return r.complete }

// A gateway that reads the events topic warns when it serves a bundle
// whose ranker takes item_age and whose data and preload files end before
// the latest event of a record its state lacks: the bundle's data ends at
// train_cutoff_ts if first_ts.npy gives its first event times, and before
// any event without the file; a record it lacks is stamped before
// complete_from, and its event at most a day after its stamp. A state that
// holds every record of the topic, as after a replay of dated events into
// a topic whose records are all stamped since complete_from, lacks none
// (D081, amended).
func TestWarnItemAges(t *testing.T) {
	complete := time.UnixMilli(1_700_000_000_000)
	latest := complete.UnixMilli() - 1 + api.MaxEventLead.Milliseconds()
	before := func(ms int64) int64 { return complete.UnixMilli() - ms }
	recency := slices.Concat(bundle.RankerFeatures, bundle.RecencyFeatures)
	for _, c := range []struct {
		name       string
		features   []string
		cutoff     int64
		firstTS    bool
		preloadEnd int64
		whole      bool
		warn       bool
	}{
		{"data to the latest event lacked", recency, latest, true, 0, false, false},
		{"data to a ms before it", recency, latest - 1, true, 0, false, true},
		{"data to 2 ms before complete_from", recency, before(2), true, 0, false, true},
		{"no first_ts.npy", recency, latest, false, 0, false, true},
		{"no first_ts.npy, preload to the latest event lacked", recency, before(1), false, latest, false, false},
		{"data and preload to 2 ms before complete_from", recency, before(2), true, before(2), false, true},
		{"no item_age", bundle.RankerFeatures, before(2), false, 0, false, false},
		{"every record read, data a year before complete_from", recency, before(365 * 86_400_000), true, 0, true, false},
	} {
		t.Run(c.name, func(t *testing.T) {
			b := &bundle.Bundle{Manifest: bundle.Manifest{ModelVersion: "v", TrainCutoffTS: c.cutoff, RankerFeatures: c.features}}
			if c.firstTS {
				b.FirstTS = []int64{math.MaxInt64}
			}
			var logged bytes.Buffer
			warnItemAges(b, slog.New(slog.NewTextHandler(&logged, nil)), topicReadAt{c.whole, complete}, c.preloadEnd)
			if got := strings.Contains(logged.String(), "item_age from a later event"); got != c.warn {
				t.Errorf("warned %v, want %v; logged:\n%s", got, c.warn, logged.String())
			}
		})
	}
}

// reading returns the reader of an open topic.
func reading(tail *events.Tail) *topicReader {
	r := &topicReader{}
	r.tail.Store(tail)
	return r
}

// metric returns the value of the sample named by series, "name{labels}"
// as the text format writes it, on srv's /metrics, and false if there is
// none.
func metric(t *testing.T, srv *api.Server, series string) (float64, bool) {
	t.Helper()
	rec := httptest.NewRecorder()
	srv.Handler().ServeHTTP(rec, httptest.NewRequest(http.MethodGet, "/metrics", nil))
	for line := range strings.Lines(rec.Body.String()) {
		if v, ok := strings.CutPrefix(strings.TrimSpace(line), series+" "); ok {
			var f float64
			if _, err := fmt.Sscan(v, &f); err != nil {
				t.Fatal(err)
			}
			return f, true
		}
	}
	return 0, false
}

// The window of a bundle is counted before it is served: its first request
// moves it by the time since, and counts nothing anew (D176).
func TestPreparerCountsTheWindow(t *testing.T) {
	now := time.Now().UnixMilli()
	feed := fresh.NewFeed(0)
	for i := range int64(100) {
		feed.Add(ev(fmt.Sprint("u", i), "item2", now-i*1000)) // the oldest long before the window
	}
	window := func(_ map[string][]byte, m map[string]any) {
		m["stream"] = map[string]any{"popular_window_ms": 50_500}
	}
	p, err := preparer(bundle.Options{}, history.NewMemory(0), localShards(t), recommend.Budgets{}, nil, feed, 0)(bundletest.Write(t, window))
	if err != nil {
		t.Fatal(err)
	}
	defer p.Close() //nolint:errcheck // the test is over
	_, _, movedBefore, before := p.Fresh.Paths()
	resp, err := p.Recommend(context.Background(), recommend.Request{User: "nobody", K: 3, TS: time.Now().UnixMilli()})
	if err != nil || len(resp.Items) == 0 || resp.Items[0].ID != "item2" {
		t.Fatalf("recommend from the window: %+v %v", resp, err)
	}
	if _, _, moved, rebuilt := p.Fresh.Paths(); rebuilt != before || moved == movedBefore {
		t.Errorf("the first request counted %d windows anew and moved %d, want 0 and at least 1", rebuilt-before, moved-movedBefore)
	}
}

// Without brokers, the events the producer stores reach the feed, an event
// sent twice counted as a duplicate; there is no lag metric.
func TestFollowDirect(t *testing.T) {
	store, feed := history.NewMemory(0), fresh.NewFeed(0)
	srv := api.New(nil, store, slog.New(slog.DiscardHandler))
	producer, stop := follow(feed, nil, events.Direct{Store: store}, srv, nil, nil)
	defer stop()
	e := events.Event{UserID: "u", ItemID: "item1", TS: 5, Kind: "rating"}
	for range 2 {
		if err := producer.Produce(context.Background(), []events.Event{e}); err != nil {
			t.Fatal(err)
		}
	}
	items, _, err := store.Before(context.Background(), "u", 6, 0)
	if err != nil {
		t.Fatal(err)
	}
	if len(items) != 1 || feed.Len() != 1 {
		t.Fatalf("store holds %v, feed %d events; want one each", items, feed.Len())
	}
	for series, want := range map[string]float64{
		`recserve_stream_events_total{result="applied"}`:   1,
		`recserve_stream_events_total{result="duplicate"}`: 1,
		`recserve_stream_events_total{result="poison"}`:    0,
	} {
		if got, ok := metric(t, srv, series); !ok || got != want {
			t.Errorf("%s = %v (present %v), want %v", series, got, ok, want)
		}
	}
	if _, ok := metric(t, srv, "recserve_stream_lag_records"); ok {
		t.Error("a lag without a topic")
	}
}

// With brokers, the feed takes every event produced to the topic after the
// start, from every partition, and none stamped before the tail's time;
// duplicates and records that hold no event are counted apart; the lag
// returns to 0.
func TestFollowTopic(t *testing.T) {
	cluster, err := kfake.NewCluster(kfake.NumBrokers(1), kfake.SeedTopics(6, events.Topic))
	if err != nil {
		t.Fatal(err)
	}
	defer cluster.Close()
	cl, err := kgo.NewClient(kgo.SeedBrokers(cluster.ListenAddrs()...), kgo.DefaultProduceTopic(events.Topic))
	if err != nil {
		t.Fatal(err)
	}
	defer cl.Close()
	produce := func(stamp time.Time, values ...string) {
		t.Helper()
		for i, v := range values {
			accepted := []kgo.RecordHeader{{Key: events.AcceptedHeader, Value: strconv.AppendInt(nil, time.Now().UnixNano(), 10)}}
			if err := cl.ProduceSync(context.Background(), &kgo.Record{Key: fmt.Appendf(nil, "k%d", i), Value: []byte(v), Headers: accepted, Timestamp: stamp}).FirstErr(); err != nil {
				t.Fatal(err)
			}
		}
	}
	value := func(user string, ts int64) string {
		return fmt.Sprintf(`{"user_id":%q,"item_id":"item1","ts":%d,"kind":"rating"}`, user, ts)
	}
	produce(time.Now().Add(-time.Hour), value("before", 1))
	tail, err := events.NewTail(context.Background(), cluster.ListenAddrs(), events.Topic, time.Now().Add(-time.Minute), slog.New(slog.DiscardHandler))
	if err != nil {
		t.Fatal(err)
	}
	defer tail.Close()
	feed := fresh.NewFeed(0)
	srv := api.New(nil, history.NewMemory(0), slog.New(slog.DiscardHandler))
	_, stop := follow(feed, reading(tail), nil, srv, slog.New(slog.DiscardHandler), func() {})
	defer stop()
	var after []string
	for i := range 20 {
		after = append(after, value(fmt.Sprint("u", i), 2))
	}
	produce(time.Now(), append(after, after[0], "{}")...)
	want := map[string]float64{
		`recserve_stream_events_total{result="applied"}`:   20,
		`recserve_stream_events_total{result="duplicate"}`: 1,
		`recserve_stream_events_total{result="poison"}`:    1,
		`recserve_stream_lag_records`:                      0,
		`recserve_stream_freshness_seconds_count`:          21,
	}
	for deadline := time.Now().Add(10 * time.Second); ; time.Sleep(10 * time.Millisecond) {
		done := true
		for series, v := range want {
			if got, ok := metric(t, srv, series); !ok || got != v {
				done = false
			}
		}
		if done {
			break
		}
		if time.Now().After(deadline) {
			t.Fatal("the feed did not take the events produced after its start")
		}
	}
	if feed.Len() != 20 {
		t.Errorf("feed holds %d events, want 20: an event stamped before the tail's time was taken", feed.Len())
	}
}

// Kafka has deleted the first records of partition 0 stamped since the
// tail's time, so the catch-up starts at its first record left: a warning
// names the partition and the millisecond after that record's time, from
// which the state holds every event, and the gauge gives it. Partition 1
// lost nothing.
func TestFollowReportsDeletedRecords(t *testing.T) {
	cluster, err := kfake.NewCluster(kfake.NumBrokers(1), kfake.SeedTopics(2, events.Topic))
	if err != nil {
		t.Fatal(err)
	}
	defer cluster.Close()
	cl, err := kgo.NewClient(kgo.SeedBrokers(cluster.ListenAddrs()...), kgo.DefaultProduceTopic(events.Topic), kgo.RecordPartitioner(kgo.ManualPartitioner()))
	if err != nil {
		t.Fatal(err)
	}
	defer cl.Close()
	now := time.Now().Truncate(time.Millisecond)
	deleted, kept := now.Add(-90*time.Minute), now.Add(-10*time.Minute)
	complete := kept.Add(time.Millisecond)
	for i, r := range []struct {
		partition int32
		stamp     time.Time
	}{{0, deleted}, {0, deleted}, {0, deleted}, {0, kept}, {0, kept}, {1, deleted}} {
		v := fmt.Sprintf(`{"user_id":"u%d","item_id":"item1","ts":%d,"kind":"view"}`, i, r.stamp.UnixMilli())
		if err := cl.ProduceSync(context.Background(), &kgo.Record{Value: []byte(v), Partition: r.partition, Timestamp: r.stamp}).FirstErr(); err != nil {
			t.Fatal(err)
		}
	}
	req := kmsg.NewPtrDeleteRecordsRequest()
	rt := kmsg.NewDeleteRecordsRequestTopic()
	rt.Topic = events.Topic
	rp := kmsg.NewDeleteRecordsRequestTopicPartition()
	rp.Partition, rp.Offset = 0, 3
	rt.Partitions = append(rt.Partitions, rp)
	req.Topics = append(req.Topics, rt)
	resp, err := req.RequestWith(context.Background(), cl)
	if err != nil {
		t.Fatal(err)
	}
	if err := kerr.ErrorForCode(resp.Topics[0].Partitions[0].ErrorCode); err != nil {
		t.Fatal(err)
	}
	var logged bytes.Buffer
	tail, err := events.NewTail(context.Background(), cluster.ListenAddrs(), events.Topic, now.Add(-2*time.Hour), slog.New(slog.NewTextHandler(&logged, nil)))
	if err != nil {
		t.Fatal(err)
	}
	defer tail.Close()
	if line := logged.String(); !strings.Contains(line, "partition=0") || !strings.Contains(line, complete.Format("2006-01-02T15:04:05.000Z07:00")) || strings.Contains(line, "partition=1") {
		t.Errorf("want a warning naming partition 0 and %v, and none naming partition 1; logged:\n%s", complete, line)
	}
	srv := api.New(nil, history.NewMemory(0), slog.New(slog.DiscardHandler))
	_, stop := follow(fresh.NewFeed(0), reading(tail), nil, srv, slog.New(slog.DiscardHandler), func() {})
	defer stop()
	if got, ok := metric(t, srv, "recserve_stream_complete_from_timestamp_seconds"); !ok || got != float64(complete.UnixMilli())/1000 {
		t.Errorf("recserve_stream_complete_from_timestamp_seconds = %v (present %v), want %v, past the time of the first record left", got, ok, float64(complete.UnixMilli())/1000)
	}
}

// A restarted gateway reads back the bundle's window, or with a retention R
// what its feed keeps: an event up to R late pairs with the events up to R
// before it, so the feed keeps those up to 2R before its newest (D081), and
// a span of R would leave out the oldest of them.
func TestCatchUpSpan(t *testing.T) {
	window, r := 14*24*time.Hour, 365*24*time.Hour
	if got := catchUpSpan(window, 0); got != window {
		t.Errorf("without a retention: %v, want the window, %v", got, window)
	}
	feed := fresh.NewFeed(r)
	newest := ev("v", "item2", 1_700_000_000_000)
	oldest := ev("u", "item1", newest.TS-(2*r).Milliseconds()+1)
	feed.Add(oldest, newest)
	if !feed.Holds(oldest.User, oldest.TS, oldest.ID) {
		t.Fatal("the feed dropped an event less than 2R before its newest")
	}
	if span := catchUpSpan(window, r); newest.TS-span.Milliseconds() > oldest.TS {
		t.Errorf("with a retention of %v: %v, which leaves out an event the feed keeps %v before its newest", r, span, time.Duration(newest.TS-oldest.TS)*time.Millisecond)
	}
}

// Without a retention a restarted gateway reads from its preload's last
// event when that is before the window; with one it reads 2R back, as its
// feed keeps nothing older.
func TestCatchUpSince(t *testing.T) {
	now, window, r := time.UnixMilli(1_800_000_000_000), time.Hour, 24*time.Hour
	old, recent := now.Add(-48*time.Hour), now.Add(-time.Minute)
	for _, c := range []struct {
		retention  time.Duration
		preloadEnd int64
		want       time.Time
	}{
		{0, 0, now.Add(-window)},
		{0, old.UnixMilli(), old},
		{0, recent.UnixMilli(), now.Add(-window)},
		{r, old.UnixMilli(), now.Add(-2 * r)},
	} {
		if got := catchUpSince(now, window, c.retention, c.preloadEnd); !got.Equal(c.want) {
			t.Errorf("retention %v, preload ending %d: %v, want %v", c.retention, c.preloadEnd, got, c.want)
		}
	}
}

// An event both in the preload, whose rows have no kind, and among the
// topic's records the catch-up reads, there of kind "view", is taken once
// (D062, D094).
func TestCatchUpTakesAPreloadedEventOnce(t *testing.T) {
	cluster, err := kfake.NewCluster(kfake.NumBrokers(1), kfake.SeedTopics(1, events.Topic))
	if err != nil {
		t.Fatal(err)
	}
	defer cluster.Close()
	cl, err := kgo.NewClient(kgo.SeedBrokers(cluster.ListenAddrs()...), kgo.DefaultProduceTopic(events.Topic))
	if err != nil {
		t.Fatal(err)
	}
	defer cl.Close()
	for _, v := range []string{`{"user_id":"u","item_id":"item1","ts":1700000000010,"kind":"view"}`, `{"user_id":"u","item_id":"item2","ts":1700000000020,"kind":"view"}`} {
		if err := cl.ProduceSync(context.Background(), &kgo.Record{Value: []byte(v)}).FirstErr(); err != nil {
			t.Fatal(err)
		}
	}
	feed := preloadFeed(t, writeSplit(t, history.Event{User: "u", Item: "item1", TS: 1_700_000_000_010}))
	tail, err := events.NewTail(context.Background(), cluster.ListenAddrs(), events.Topic, time.Now().Add(-time.Hour), slog.New(slog.DiscardHandler))
	if err != nil {
		t.Fatal(err)
	}
	defer tail.Close()
	n, err := catchUp(reading(tail), feed)
	if err != nil {
		t.Fatal(err)
	}
	if n != 2 || feed.Len() != 2 {
		t.Fatalf("read %d events, feed holds %d; want 2 and 2: the preloaded event of item1 taken again", n, feed.Len())
	}
}

// A record that repeats a preloaded row under a kind, produced while the
// gateway runs, is taken once, as after a restart; so is an event that two
// records give under two kinds and the preload does not hold (D062, D094).
func TestFollowTakesAnEventOnceWhateverItsKind(t *testing.T) {
	cluster, err := kfake.NewCluster(kfake.NumBrokers(1), kfake.SeedTopics(1, events.Topic))
	if err != nil {
		t.Fatal(err)
	}
	defer cluster.Close()
	brokers := cluster.ListenAddrs()
	preload := writeSplit(t, history.Event{User: "u", Item: "item1", TS: 1_700_000_000_010})
	running := preloadFeed(t, preload)
	tail, err := events.NewTail(context.Background(), brokers, events.Topic, time.Now(), slog.New(slog.DiscardHandler))
	if err != nil {
		t.Fatal(err)
	}
	defer tail.Close()
	if _, err := catchUp(reading(tail), running); err != nil {
		t.Fatal(err)
	}
	srv := api.New(nil, history.NewMemory(0), slog.New(slog.DiscardHandler))
	_, stop := follow(running, reading(tail), nil, srv, slog.New(slog.DiscardHandler), func() {})
	produceEvents(t, brokers, `{"user_id":"u","item_id":"item1","ts":1700000000010,"kind":"view"}`,
		`{"user_id":"u","item_id":"item2","ts":1700000000020,"kind":"rating"}`, `{"user_id":"u","item_id":"item2","ts":1700000000020,"kind":"view"}`)
	for deadline := time.Now().Add(5 * time.Second); time.Now().Before(deadline); time.Sleep(20 * time.Millisecond) {
		a, _ := metric(t, srv, `recserve_stream_events_total{result="applied"}`)
		d, _ := metric(t, srv, `recserve_stream_events_total{result="duplicate"}`)
		if a+d == 3 {
			break
		}
	}
	stop()
	restarted := preloadFeed(t, preload)
	tail2, err := events.NewTail(context.Background(), brokers, events.Topic, time.Now().Add(-time.Hour), slog.New(slog.DiscardHandler))
	if err != nil {
		t.Fatal(err)
	}
	defer tail2.Close()
	if _, err := catchUp(reading(tail2), restarted); err != nil {
		t.Fatal(err)
	}
	if running.Len() != 2 || restarted.Len() != 2 {
		t.Errorf("the running gateway keeps %d events, the restarted one %d; want 2 and 2", running.Len(), restarted.Len())
	}
}

// preloadFeed returns a feed holding the split file's rows.
func preloadFeed(t *testing.T, path string) *fresh.Feed {
	t.Helper()
	feed := fresh.NewFeed(0)
	if _, _, err := preloadHistory(context.Background(), history.NewMemory(0), feed, path, 100_000); err != nil {
		t.Fatal(err)
	}
	return feed
}

// produceEvents produces values to the events topic in one batch.
func produceEvents(t *testing.T, brokers []string, values ...string) {
	t.Helper()
	cl, err := kgo.NewClient(kgo.SeedBrokers(brokers...), kgo.DefaultProduceTopic(events.Topic))
	if err != nil {
		t.Fatal(err)
	}
	defer cl.Close()
	records := make([]*kgo.Record, len(values))
	for i, v := range values {
		records[i] = &kgo.Record{Value: []byte(v)}
	}
	if err := cl.ProduceSync(context.Background(), records...).FirstErr(); err != nil {
		t.Fatal(err)
	}
}

// writeSplit writes rows as a split file.
func writeSplit(t *testing.T, rows ...history.Event) string {
	t.Helper()
	path := filepath.Join(t.TempDir(), "split.csv.gz")
	f, err := os.Create(path)
	if err != nil {
		t.Fatal(err)
	}
	var b strings.Builder
	b.WriteString("user_id,parent_asin,rating,timestamp\n")
	for _, r := range rows {
		fmt.Fprintf(&b, "%s,%s,5.0,%d\n", r.User, r.Item, r.TS)
	}
	z := gzip.NewWriter(f)
	if _, err := io.WriteString(z, b.String()); err != nil {
		t.Fatal(err)
	}
	if err := z.Close(); err != nil {
		t.Fatal(err)
	}
	if err := f.Close(); err != nil {
		t.Fatal(err)
	}
	return path
}

// runGateway runs the gateway on the bundle dir with the -preload files
// preload and, unless brokers is empty, -kafka-brokers brokers until it
// is ready, and returns its address and the function that stops it.
func runGateway(t *testing.T, dir, preload, brokers string) (string, func()) {
	t.Helper()
	return runGatewayLog(t, slog.New(slog.NewTextHandler(io.Discard, nil)), dir, preload, brokers)
}

// runGatewayLog is runGateway logging to log.
func runGatewayLog(t *testing.T, log *slog.Logger, dir, preload, brokers string) (string, func()) {
	t.Helper()
	ln, err := net.Listen("tcp", "127.0.0.1:0")
	if err != nil {
		t.Fatal(err)
	}
	addr := ln.Addr().String()
	if err := ln.Close(); err != nil {
		t.Fatal(err)
	}
	done := make(chan error, 1)
	go func() {
		done <- run(log, addr, "", "", dir, "", preload, "", "", brokers, 2*time.Second, shard.DefaultConfig, "", 0, time.Minute,
			recommend.Budgets{}, 0, time.Minute, 5*time.Second, 0, experiment.None(), false, false, 0, api.Limits{}, "", "")
	}()
	for deadline := time.Now().Add(20 * time.Second); ; time.Sleep(20 * time.Millisecond) {
		resp, err := http.Get("http://" + addr + "/readyz")
		if err == nil && resp.Body.Close() == nil && resp.StatusCode == http.StatusOK {
			break
		}
		if time.Now().After(deadline) {
			t.Fatal("the gateway is not ready")
		}
	}
	return addr, func() {
		t.Helper()
		if err := syscall.Kill(os.Getpid(), syscall.SIGTERM); err != nil {
			t.Fatal(err)
		}
		select {
		case err := <-done:
			if err != nil {
				t.Fatal(err)
			}
		case <-time.After(20 * time.Second):
			t.Fatal("still running 20 s after SIGTERM")
		}
	}
}

// A gateway started on a bundle with a window serves it from the state:
// the preload is in it, and an event sent to /v1/events reaches it.
func TestRunStreamState(t *testing.T) {
	dir := bundletest.Write(t, withWindow)
	preload := writeSplit(t, sold(1_700_000_000_010, "item2", "item5")...)
	addr, stop := runGateway(t, dir, preload, "")
	defer stop()
	items := func(k int) []string {
		code, out := post(t, "http://"+addr+"/v1/recommend", fmt.Sprintf(`{"user_id":"w","k":%d,"ts":1700000000100}`, k))
		if code != http.StatusOK {
			t.Fatalf("recommend: %d %v", code, out)
		}
		var ids []string
		for _, it := range out["items"].([]any) {
			ids = append(ids, it.(map[string]any)["id"].(string))
		}
		slices.Sort(ids)
		return ids
	}
	if got := items(2); !slices.Equal(got, []string{"item2", "item5"}) {
		t.Fatalf("before the event: %v, want the preload's items", got)
	}
	for n := range recommend.Sellers {
		if code, out := post(t, "http://"+addr+"/v1/events", fmt.Sprintf(`{"events":[{"user_id":"v%d","item_id":"item9","ts":1700000000050,"kind":"rating"}]}`, n)); code != http.StatusAccepted {
			t.Fatalf("events: %d %v", code, out)
		}
	}
	if got := items(3); !slices.Equal(got, []string{"item2", "item5", "item9"}) {
		t.Fatalf("after the event: %v, want item9 too", got)
	}
}

// Every -preload file is read, so a returning customer is known whichever
// file holds their events, as with the train, valid and test files of a
// shop: the answer leaves out the item they had and its coverage names the
// shards searched for them. A stranger's coverage is null, as no user vector
// was searched for, and neither answer is degraded.
func TestRunPreloadsEveryFile(t *testing.T) {
	had := map[string]string{"u1": "item2", "u2": "item5", "u3": "item9"}
	var files []string
	for _, user := range []string{"u1", "u2", "u3"} {
		files = append(files, writeSplit(t, history.Event{User: user, Item: had[user], TS: 1_700_000_000_010}))
	}
	addr, stop := runGateway(t, bundletest.Write(t), strings.Join(files, ","), "")
	defer stop()
	for _, user := range []string{"u1", "u2", "u3", "stranger"} {
		code, out := post(t, "http://"+addr+"/v1/recommend", fmt.Sprintf(`{"user_id":%q,"k":12,"ts":1700000000100}`, user))
		if code != http.StatusOK || len(out["degraded"].([]any)) > 0 {
			t.Fatalf("%s: %d %v", user, code, out)
		}
		item, known := had[user]
		if searched := out["coverage"] != nil; searched != known {
			t.Errorf("%s: coverage %v, want one only for a returning customer", user, out["coverage"])
		}
		for _, it := range out["items"].([]any) {
			if id := it.(map[string]any)["id"]; known && id == item {
				t.Errorf("%s was recommended %s, which they had", user, item)
			}
		}
	}
}

// Without a stream window behind.npy says of which items a history is read:
// not of one that six customers have. A bundle without the file, as 0.6.0
// built it, gives a returning customer the best sellers alone, with a stream
// window too, and the log says so (D422).
func TestRunWithoutAWindowOrACount(t *testing.T) {
	preload := writeSplit(t, ev("u", "item2", 1_700_000_000_010))
	for _, c := range []struct {
		name         string
		edit         bundletest.Edit
		read, warned bool
	}{
		{"seven customers", func(map[string][]byte, map[string]any) {}, true, false},
		{"six", func(f map[string][]byte, _ map[string]any) {
			f["behind.npy"] = npy.Encode([]int{bundletest.Items + 1}, slices.Repeat([]float32{6}, bundletest.Items+1), nil)
		}, false, false},
		{"0.6.0", func(f map[string][]byte, _ map[string]any) { delete(f, "behind.npy") }, false, true},
		{"0.6.0 with a window", func(f map[string][]byte, m map[string]any) { delete(f, "behind.npy"); withWindow(f, m) }, false, true},
	} {
		var logged bytes.Buffer
		addr, stop := runGatewayLog(t, slog.New(slog.NewTextHandler(&logged, nil)), bundletest.Write(t, c.edit), preload, "")
		code, out := post(t, "http://"+addr+"/v1/recommend", `{"user_id":"u","k":12,"ts":1700000000100}`)
		stop()
		items := out["items"].([]any)
		if code != http.StatusOK || len(out["degraded"].([]any)) > 0 || (out["coverage"] != nil) != c.read || !c.read && (len(items) != 2 || items[0].(map[string]any)["id"] != "item3") {
			t.Errorf("%s: %d %v, want the history read %v, and else the bundle's best sellers", c.name, code, out, c.read)
		}
		if strings.Contains(logged.String(), "behind.npy") != c.warned {
			t.Errorf("%s: want a warning %v in the log:\n%s", c.name, c.warned, logged.String())
		}
	}
}

// A gateway does not start on a -preload file with a row that names no user
// or no item, and says which file and line (D088).
func TestRunRefusesAPreloadWithoutAUser(t *testing.T) {
	good := writeSplit(t, history.Event{User: "u", Item: "item2", TS: 1_700_000_000_010})
	for _, row := range []history.Event{{Item: "item5", TS: 1_700_000_000_020}, {User: "u", TS: 1_700_000_000_020}} {
		bad := writeSplit(t, history.Event{User: "u", Item: "item2", TS: 1_700_000_000_010}, row)
		dir, done := bundletest.Write(t), make(chan error, 1)
		go func() {
			done <- run(slog.New(slog.DiscardHandler), "127.0.0.1:0", "", "", dir, "", good+","+bad, "", "", "", 2*time.Second,
				shard.DefaultConfig, "", 0, time.Minute, recommend.Budgets{}, 0, time.Minute, 5*time.Second, 0, experiment.None(), false, false, 0, api.Limits{}, "", "")
		}()
		var err error
		select {
		case err = <-done:
		case <-time.After(5 * time.Second):
			if err := syscall.Kill(os.Getpid(), syscall.SIGTERM); err != nil {
				t.Fatal(err)
			}
			t.Fatalf("row %+v: serving 5 s after its start (then %v), want an exit", row, <-done)
		}
		if err == nil || !strings.Contains(err.Error(), bad+" line 3: ") || !strings.Contains(err.Error(), "is empty") {
			t.Errorf("row %+v: %v, want the start refused with %s line 3", row, err, bad)
		}
	}
}

// A user with no events, at a time whose stream window holds none, as
// after a start whose preload ends before the window, is answered from the
// bundle's popular list, items 3 and 1, with stream_window_empty in
// degraded; at a time whose window holds the preload, from the state, not
// degraded (SPEC §5).
func TestRunEmptyWindow(t *testing.T) {
	dir := bundletest.Write(t, withWindow)
	preload := writeSplit(t, sold(1_700_000_000_010, "item2", "item5")...)
	addr, stop := runGateway(t, dir, preload, "")
	defer stop()
	for _, c := range []struct {
		ts       int64
		items    []string
		degraded []any
	}{
		{1_700_000_010_000, []string{"item1", "item3"}, []any{"stream_window_empty"}},
		{1_700_000_000_100, []string{"item2", "item5"}, []any{}},
	} {
		code, out := post(t, "http://"+addr+"/v1/recommend", fmt.Sprintf(`{"user_id":"w","k":2,"ts":%d}`, c.ts))
		if code != http.StatusOK {
			t.Fatalf("recommend at %d: %d %v", c.ts, code, out)
		}
		var ids []string
		for _, it := range out["items"].([]any) {
			ids = append(ids, it.(map[string]any)["id"].(string))
		}
		slices.Sort(ids)
		if !slices.Equal(ids, c.items) || !slices.Equal(out["degraded"].([]any), c.degraded) {
			t.Fatalf("at %d: items %v, degraded %v; want %v, %v", c.ts, ids, out["degraded"], c.items, c.degraded)
		}
	}
}

// withRecency gives a test bundle stream_golden.jsonl's window of 7 days,
// its ranker over the eight features and its golden cases, and the first
// event times of the events before them, where the bundle's data ends.
func withRecency(t *testing.T) func(map[string][]byte, map[string]any) {
	ranker, golden := onnxtest.Model(t, "stream_ranker.onnx"), onnxtest.Model(t, "stream_golden.jsonl")
	return func(f map[string][]byte, m map[string]any) {
		f["ranker.onnx"], f["golden.jsonl"] = ranker, golden
		f["first_ts.npy"] = npy.Encode([]int{bundletest.Items + 1}, nil, onnxtest.StreamFirstTS())
		m["ranker_features"] = slices.Concat(bundle.RankerFeatures, bundle.RecencyFeatures)
		m["stream"] = map[string]any{"popular_window_ms": 7 * 86_400_000}
		m["train_cutoff_ts"] = onnxtest.StreamTS - 1
	}
}

// A gateway with Kafka, started on a bundle whose ranker takes item_age,
// warns of item ages from a later event when the topic holds records
// stamped before the span it reads back, and not when it reads every
// record of the topic, as after dated events, here from before and after
// the bundle's data end, were replayed into it since the span's start
// (D081, amended). One that started while no broker answered warns once it
// has read the topic (D103).
func TestRunWarnsOfItemAges(t *testing.T) {
	if err := onnx.Init(onnxtest.Lib(t)); err != nil {
		t.Fatal(err)
	}
	dir := bundletest.Write(t, withRecency(t))
	for _, c := range []struct {
		name  string
		stamp time.Duration // of the topic's records, from now
		late  bool          // the brokers do not answer at the start
		warn  bool
	}{
		{"records stamped before the span", -30 * 24 * time.Hour, false, true},
		{"every record read", -time.Hour, false, false},
		{"records stamped before the span, read late", -30 * 24 * time.Hour, true, true},
		{"every record read late", -time.Hour, true, false},
	} {
		t.Run(c.name, func(t *testing.T) {
			cluster, err := kfake.NewCluster(kfake.NumBrokers(1), kfake.SeedTopics(1, events.Topic))
			if err != nil {
				t.Fatal(err)
			}
			defer cluster.Close()
			cl, err := kgo.NewClient(kgo.SeedBrokers(cluster.ListenAddrs()...), kgo.DefaultProduceTopic(events.Topic))
			if err != nil {
				t.Fatal(err)
			}
			defer cl.Close()
			for _, ts := range []int64{onnxtest.StreamTS - 2, 1_700_000_000_030} {
				v := fmt.Sprintf(`{"user_id":"v","item_id":"item4","ts":%d,"kind":"view"}`, ts)
				if err := cl.ProduceSync(context.Background(), &kgo.Record{Value: []byte(v), Timestamp: time.Now().Add(c.stamp)}).FirstErr(); err != nil {
					t.Fatal(err)
				}
			}
			brokers := cluster.ListenAddrs()[0]
			proxy := infratest.NewProxy(t, brokers)
			if c.late {
				proxy.Refuse()
				brokers = proxy.Addr()
				shortWait(t)
			}
			var logged bytes.Buffer
			addr, stop := runGatewayLog(t, slog.New(slog.NewTextHandler(&logged, nil)), dir, "", brokers)
			proxy.Pass()
			caughtUp(t, addr)
			stop()
			if got := strings.Contains(logged.String(), "item_age from a later event"); got != c.warn {
				t.Errorf("warned %v, want %v; logged:\n%s", got, c.warn, logged.String())
			}
		})
	}
}

// A gateway without a retention, restarted, reads the events topic from
// the last event of its preload files, so its state again holds the events
// it took while serving whose records are stamped before its window: its
// co-occurrence rows, and so its answers, are those it had before the
// restart (D062, amended).
func TestRunRestartedReadsSinceThePreload(t *testing.T) {
	cluster, err := kfake.NewCluster(kfake.NumBrokers(1), kfake.SeedTopics(1, events.Topic))
	if err != nil {
		t.Fatal(err)
	}
	defer cluster.Close()
	brokers := strings.Join(cluster.ListenAddrs(), ",")
	// u's items, item3 and item4, have no vector, so u's answer at a time
	// whose window of 1,000 ms holds no event comes from the state's
	// co-occurrence rows alone.
	dir := bundletest.Write(t, withWindow, func(f map[string][]byte, _ map[string]any) {
		v := onnxtest.MeanVectors()
		clear(v[3*2 : 5*2])
		f["items.npy"] = npy.Encode([]int{bundletest.Items + 1, 2}, v, nil)
		f["golden.jsonl"] = []byte(bundletest.GoldenLine(t, v, 50, []int32{1}))
	})
	preload := writeSplit(t, append(sold(1_700_000_000_000, "item3", "item4"), ev("u", "item3", 1_700_000_000_010), ev("u", "item4", 1_700_000_000_020))...)
	answer := func(addr string) string {
		code, out := post(t, "http://"+addr+"/v1/recommend", `{"user_id":"u","k":10,"ts":1700000010000}`)
		if code != http.StatusOK {
			t.Fatalf("recommend: %d %v", code, out)
		}
		return fmt.Sprint(out["items"])
	}
	addr, stop := runGateway(t, dir, preload, brokers)
	preloaded := answer(addr)
	cl, err := kgo.NewClient(kgo.SeedBrokers(cluster.ListenAddrs()...), kgo.DefaultProduceTopic(events.Topic))
	if err != nil {
		t.Fatal(err)
	}
	defer cl.Close()
	// v pairs item9 with item4 after the preload's end, in records stamped
	// an hour ago, before the window of the next start.
	for _, v := range []string{`{"user_id":"v","item_id":"item4","ts":1700000000030,"kind":"view"}`, `{"user_id":"v","item_id":"item9","ts":1700000000040,"kind":"view"}`} {
		if err := cl.ProduceSync(context.Background(), &kgo.Record{Value: []byte(v), Timestamp: time.Now().Add(-time.Hour)}).FirstErr(); err != nil {
			t.Fatal(err)
		}
	}
	before := preloaded
	for deadline := time.Now().Add(10 * time.Second); before == preloaded; time.Sleep(20 * time.Millisecond) {
		if time.Now().After(deadline) {
			t.Fatalf("the answer is still %s: the gateway did not take the topic's events", preloaded)
		}
		before = answer(addr)
	}
	stop()
	addr, stop = runGateway(t, dir, preload, brokers)
	defer stop()
	if after := answer(addr); after != before {
		t.Errorf("after the restart %s, before it %s", after, before)
	}
}
