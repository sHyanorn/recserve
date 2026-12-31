package main

import (
	"bytes"
	"context"
	"errors"
	"fmt"
	"io"
	"log/slog"
	"math/rand/v2"
	"net"
	"net/http"
	"net/http/httptest"
	"os"
	"slices"
	"strconv"
	"strings"
	"syscall"
	"testing"
	"time"

	"github.com/twmb/franz-go/pkg/kfake"
	"github.com/twmb/franz-go/pkg/kgo"
	"github.com/valkey-io/valkey-go"

	"github.com/sHyanorn/recserve/internal/api"
	"github.com/sHyanorn/recserve/internal/bundle/bundletest"
	"github.com/sHyanorn/recserve/internal/events"
	"github.com/sHyanorn/recserve/internal/experiment"
	"github.com/sHyanorn/recserve/internal/fresh"
	"github.com/sHyanorn/recserve/internal/history"
	"github.com/sHyanorn/recserve/internal/infratest"
	"github.com/sHyanorn/recserve/internal/recommend"
	"github.com/sHyanorn/recserve/internal/shard"
)

// runOnValkey runs the gateway on the Valkey server at addr, with cache and
// without stage budgets, and returns the URLs of its API and its admin API
// and the channel that gets what it ends with.
func runOnValkey(t *testing.T, log *slog.Logger, addr, brokers, preload string) (url, admin string, done chan error) {
	t.Helper()
	listen := make([]string, 2)
	for i := range listen {
		s := httptest.NewServer(nil)
		listen[i] = s.Listener.Addr().String()
		s.Close()
	}
	dir := bundletest.Write(t)
	done = make(chan error, 1)
	go func() {
		done <- run(log, listen[0], listen[1], "", dir, "", preload, "", addr, brokers, 2*time.Second, shard.DefaultConfig, "", 0, time.Minute,
			recommend.Budgets{}, 100, time.Minute, 5*time.Second, 0, experiment.None(), false, false, 0, api.Limits{}, "", "")
	}()
	url, admin = "http://"+listen[0], "http://"+listen[1]
	for deadline := time.Now().Add(20 * time.Second); ; time.Sleep(20 * time.Millisecond) {
		resp, err := http.Get(url + "/readyz")
		if err == nil && resp.Body.Close() == nil && resp.StatusCode == http.StatusOK {
			return url, admin, done
		}
		select {
		case err := <-done:
			t.Fatalf("the gateway stopped before it was ready: %v", err)
		default:
		}
		if time.Now().After(deadline) {
			t.Fatal("the gateway is not ready")
		}
	}
}

// A gateway started while Valkey cannot be reached serves: its answers report
// history_unavailable and stock_unavailable, and /v1/events, which writes to
// Valkey, answers 503. Once Valkey is back, and not before the -preload file is in it, answers
// come from the histories (D097).
func TestStartWithoutValkey(t *testing.T) {
	proxy := infratest.NewProxy(t, infratest.ValkeyAddr(t))
	proxy.Refuse()
	user := fmt.Sprintf("late-%016x", rand.Uint64())
	// The bundle recommends item3 to a stranger. The customer who has it comes
	// last in the file, so histories read before it is loaded whole offer it.
	rows := make([]history.Event, 20_000, 20_001)
	for i := range rows {
		rows[i] = history.Event{User: fmt.Sprint(user, "-", i), Item: "item1", TS: 1_700_000_000_000}
	}
	url, admin, done := runOnValkey(t, slog.New(slog.DiscardHandler), proxy.Addr(), "", writeSplit(t, append(rows, history.Event{User: user, Item: "item3", TS: 1_700_000_000_010})...))
	ask := func() (items []string, degraded []any) {
		code, out := post(t, url+"/v1/recommend", fmt.Sprintf(`{"user_id":%q,"k":12,"ts":1700000000100}`, user))
		if code != http.StatusOK {
			t.Fatalf("recommend: %d %v", code, out)
		}
		for _, it := range out["items"].([]any) {
			items = append(items, it.(map[string]any)["id"].(string))
		}
		return items, out["degraded"].([]any)
	}
	event := fmt.Sprintf(`{"events":[{"user_id":%q,"item_id":"item5","ts":1700000000020}]}`, user)
	for range 3 {
		if items, degraded := ask(); !slices.Contains(items, "item3") || !slices.Equal(degraded, []any{"history_unavailable", "stock_unavailable"}) {
			t.Fatalf("without Valkey: %v, degraded %v", items, degraded)
		}
	}
	if code, out := post(t, url+"/v1/events", event); code != http.StatusServiceUnavailable {
		t.Fatalf("/v1/events without Valkey: %d %v", code, out)
	}

	// A file that Valkey does not take is not loaded, whatever the stream
	// state or the memory holds of it.
	if code, out := post(t, admin+"/v1/admin/preload", fmt.Sprintf(`{"files":[%q]}`, writeSplit(t, history.Event{User: user, Item: "item7", TS: 1_700_000_000_015}))); code != http.StatusUnprocessableEntity {
		t.Fatalf("/v1/admin/preload without Valkey: %d %v", code, out)
	}

	proxy.Pass()
	for deadline := time.Now().Add(20 * time.Second); ; time.Sleep(time.Millisecond) {
		items, degraded := ask()
		if len(degraded) == 0 {
			if slices.Contains(items, "item3") {
				t.Fatalf("the first answer that is not degraded offers item3, which the -preload file holds: %v", items)
			}
			break
		}
		if time.Now().After(deadline) {
			t.Fatalf("still degraded 20 s after Valkey is back: %v", degraded)
		}
	}
	if code, out := post(t, url+"/v1/events", event); code != http.StatusAccepted {
		t.Fatalf("/v1/events with Valkey back: %d %v", code, out)
	}
	if items, _ := ask(); slices.Contains(items, "item5") {
		t.Fatalf("the event taken after Valkey was back is not in the history: %v", items)
	}
	if err := syscall.Kill(os.Getpid(), syscall.SIGTERM); err != nil {
		t.Fatal(err)
	}
	if err := <-done; err != nil {
		t.Fatal(err)
	}
}

// A gateway that starts on a Valkey without the -preload files serves once
// Valkey has all of them (D324). The customer who has item3 comes last.
func TestTheFirstAnswerHasThePreloadedHistory(t *testing.T) {
	user := fmt.Sprintf("first-%016x", rand.Uint64())
	rows := make([]history.Event, 300_000, 300_001)
	for i := range rows {
		rows[i] = history.Event{User: fmt.Sprint(user, "-", i%30_000), Item: "item1", TS: 1_700_000_000_000 + int64(i)}
	}
	url, _, done := runOnValkey(t, slog.New(slog.DiscardHandler), infratest.ValkeyAddr(t), "", writeSplit(t, append(rows, history.Event{User: user, Item: "item3", TS: 1_700_000_300_000})...))
	code, out := post(t, url+"/v1/recommend", fmt.Sprintf(`{"user_id":%q,"k":12,"ts":1700000400000}`, user))
	if code != http.StatusOK || len(out["degraded"].([]any)) != 0 {
		t.Fatalf("recommend: %d %v", code, out)
	}
	for _, it := range out["items"].([]any) {
		if it.(map[string]any)["id"] == "item3" {
			t.Errorf("the first answer offers item3, which the -preload file holds: %v", out["items"])
		}
	}
	if err := syscall.Kill(os.Getpid(), syscall.SIGTERM); err != nil {
		t.Fatal(err)
	}
	if err := <-done; err != nil {
		t.Fatal(err)
	}
}

// The checks of a start are made once Valkey is back: a gateway with another
// -history-retention than ingest's then stops with the error it stops with at
// a start with Valkey (D082), having read no history.
func TestStartWithoutValkeyChecksTheRetention(t *testing.T) {
	addr := infratest.ValkeyAddr(t)
	client := infratest.ValkeyClient(t, addr)
	do := func(cmd func(valkey.Client) valkey.Completed) {
		t.Helper()
		ctx := context.Background()
		if err := client.Do(ctx, func(c valkey.Client) error { return c.Do(ctx, cmd(c)).Error() }); err != nil {
			t.Fatal(err)
		}
	}
	do(func(c valkey.Client) valkey.Completed {
		return c.B().Set().Key("history-retention").Value("3600000").Build()
	})
	t.Cleanup(func() {
		do(func(c valkey.Client) valkey.Completed { return c.B().Del().Key("history-retention").Build() })
	})
	proxy := infratest.NewProxy(t, addr)
	proxy.Refuse()
	var logged bytes.Buffer
	_, _, done := runOnValkey(t, slog.New(slog.NewTextHandler(&logged, nil)), proxy.Addr(), "127.0.0.1:1", "")
	proxy.Pass()
	select {
	case err := <-done:
		if !errors.Is(err, history.ErrOtherRetention) {
			t.Fatalf("stopped with %v, want %v", err, history.ErrOtherRetention)
		}
	case <-time.After(20 * time.Second):
		t.Fatal("still running 20 s after Valkey is back with another retention")
	}
	if strings.Contains(logged.String(), "read from now on") {
		t.Fatalf("the histories were read: %s", logged.String())
	}
}

// shortWait makes a gateway started while no broker answers serve soon.
func shortWait(t *testing.T) {
	t.Helper()
	limit := events.AnswerLimit
	events.AnswerLimit = 300 * time.Millisecond
	t.Cleanup(func() { events.AnswerLimit = limit })
}

// gauge returns the value of a metric without labels on the gateway at addr,
// as its /metrics writes it.
func gauge(t *testing.T, addr, name string) string {
	t.Helper()
	resp, err := http.Get("http://" + addr + "/metrics")
	if err != nil {
		t.Fatal(err)
	}
	defer resp.Body.Close() //nolint:errcheck // read to its end below
	body, err := io.ReadAll(resp.Body)
	if err != nil {
		t.Fatal(err)
	}
	for line := range strings.Lines(string(body)) {
		if v, ok := strings.CutPrefix(line, name+" "); ok {
			return strings.TrimSpace(v)
		}
	}
	return ""
}

// caughtUp waits until the gateway at addr holds the events topic.
func caughtUp(t *testing.T, addr string) {
	t.Helper()
	for deadline := time.Now().Add(20 * time.Second); gauge(t, addr, "recserve_stream_caught_up") != "1"; time.Sleep(20 * time.Millisecond) {
		if time.Now().After(deadline) {
			t.Fatal("the events topic is not read 20 s after a broker answers")
		}
	}
}

// A gateway that keeps the stream state, started while no broker answers,
// serves the state of its -preload files after a short wait. Its answers
// report stream_incomplete and its metrics that the topic is not read. Once a
// broker answers it goes on without the topic, which does not exist yet, and
// once that does it reads what it missed: the first answer that is not
// degraded has it, and later events follow (D103).
func TestStartWithoutKafka(t *testing.T) {
	shortWait(t)
	proxy := infratest.NewProxy(t, "")
	proxy.Refuse()
	dir := bundletest.Write(t, withWindow, func(f map[string][]byte, _ map[string]any) { delete(f, "similar.npy") }) // as one of before 0.6.0
	preload := writeSplit(t, sold(1_700_000_000_010, "item2", "item5")...)
	var logged bytes.Buffer
	addr, stop := runGatewayLog(t, slog.New(slog.NewTextHandler(&logged, nil)), dir, preload, proxy.Addr())
	ask := func(route, body string) (items, degraded string) {
		t.Helper()
		code, out := post(t, "http://"+addr+route, body)
		if code != http.StatusOK {
			t.Fatalf("%s: %d %v", route, code, out)
		}
		var ids []string
		for _, it := range out["items"].([]any) {
			ids = append(ids, it.(map[string]any)["id"].(string))
		}
		slices.Sort(ids)
		return strings.Join(ids, " "), fmt.Sprint(out["degraded"])
	}
	stranger := func(k int) (string, string) { // the k first items of the state's window
		return ask("/v1/recommend", fmt.Sprintf(`{"user_id":"w","k":%d,"ts":1700000000100}`, k))
	}
	missed := func(when string) {
		t.Helper()
		if items, degraded := stranger(2); items != "item2 item5" || degraded != "[stream_incomplete]" {
			t.Fatalf("%s: %s, degraded %s; want the preload's items and stream_incomplete", when, items, degraded)
		}
		if up, lag := gauge(t, addr, "recserve_stream_caught_up"), gauge(t, addr, "recserve_stream_lag_records"); up != "0" || lag != "NaN" {
			t.Fatalf("%s: recserve_stream_caught_up %s, recserve_stream_lag_records %s; want 0 and NaN", when, up, lag)
		}
	}
	missed("without a broker")
	if _, degraded := ask("/v1/similar", `{"item_id":"item2","k":12,"ts":1700000000100}`); degraded != "[stream_incomplete]" {
		t.Fatalf("an item page with best sellers of the state: degraded %s", degraded)
	}

	_, port, err := net.SplitHostPort(proxy.Addr())
	if err != nil {
		t.Fatal(err)
	}
	n, err := strconv.Atoi(port)
	if err != nil {
		t.Fatal(err)
	}
	cluster, err := kfake.NewCluster(kfake.NumBrokers(1), kfake.Ports(n), kfake.AllowAutoTopicCreation(), kfake.DefaultNumPartitions(2))
	if err != nil {
		t.Fatal(err)
	}
	defer cluster.Close()
	time.Sleep(time.Second)
	missed("without the topic")

	cl, err := kgo.NewClient(kgo.SeedBrokers(cluster.ListenAddrs()...), kgo.DefaultProduceTopic(events.Topic), kgo.AllowAutoTopicCreation())
	if err != nil {
		t.Fatal(err)
	}
	defer cl.Close()
	produce := func(item string, ts int64) {
		t.Helper()
		for n := range recommend.Sellers {
			v := fmt.Sprintf(`{"user_id":"v%d","item_id":%q,"ts":%d,"kind":"view"}`, n, item, ts)
			if err := cl.ProduceSync(context.Background(), &kgo.Record{Value: []byte(v)}).FirstErr(); err != nil {
				t.Fatal(err)
			}
		}
	}
	until := func(want string) {
		t.Helper()
		for deadline := time.Now().Add(20 * time.Second); ; time.Sleep(5 * time.Millisecond) {
			items, degraded := stranger(len(strings.Fields(want)))
			if items == want && degraded == "[]" {
				return
			}
			if time.Now().After(deadline) {
				t.Fatalf("%s, degraded %s 20 s after the event; want %s", items, degraded, want)
			}
		}
	}
	produce("item9", 1_700_000_000_050)
	until("item2 item5 item9")
	if up := gauge(t, addr, "recserve_stream_caught_up"); up != "1" {
		t.Errorf("recserve_stream_caught_up %s after the topic is read", up)
	}
	produce("item7", 1_700_000_000_060)
	until("item2 item5 item7 item9")
	stop()
	for _, want := range []string{"no Kafka broker answers", "connection refused", "the events topic is read", "/v1/similar answers with the best sellers alone"} {
		if !strings.Contains(logged.String(), want) {
			t.Errorf("the log does not say %q:\n%s", want, logged.String())
		}
	}
}

// A gateway that reads the topic late, while it serves, ends with the state
// of one started with Kafka up, on random events of which many are late,
// share a time or are repeated, so its answers are the same (D103).
func TestLateReadGivesTheStateOfARestart(t *testing.T) {
	const base, window = 1_700_000_000_000, 100
	r := rand.New(rand.NewPCG(103, 0))
	cluster, err := kfake.NewCluster(kfake.NumBrokers(1), kfake.SeedTopics(2, events.Topic))
	if err != nil {
		t.Fatal(err)
	}
	defer cluster.Close()
	cl, err := kgo.NewClient(kgo.SeedBrokers(cluster.ListenAddrs()...), kgo.DefaultProduceTopic(events.Topic), kgo.ProducerBatchCompression(kgo.NoCompression()))
	if err != nil {
		t.Fatal(err)
	}
	defer cl.Close()
	var records []*kgo.Record
	kind := strings.Repeat("x", 4_000) // so that a partition takes several fetches, with events late for the ones before
	for i := range 1_500 {
		user := fmt.Sprint("u", r.IntN(40))
		v := fmt.Appendf(nil, `{"user_id":%q,"item_id":"item%d","ts":%d,"kind":%q}`, user, 1+r.IntN(bundletest.Items), base+i/5+r.IntN(300), kind)
		records = append(records, &kgo.Record{Key: []byte(user), Value: v})
		if i%10 == 0 {
			again := records[r.IntN(len(records))]
			records = append(records, &kgo.Record{Key: again.Key, Value: again.Value})
		}
	}
	if err := cl.ProduceSync(context.Background(), records...).FirstErr(); err != nil {
		t.Fatal(err)
	}
	discard := slog.New(slog.DiscardHandler)
	topic := func() *topicReader {
		tail, err := events.NewTail(context.Background(), cluster.ListenAddrs(), events.Topic, time.UnixMilli(0), discard)
		if err != nil {
			t.Fatal(err)
		}
		t.Cleanup(tail.Close)
		return reading(tail)
	}
	state := func(feed *fresh.Feed) *fresh.State {
		s, release := feed.State("bundle", bundletest.Items, func(raw string) (int32, bool) {
			n, err := strconv.Atoi(strings.TrimPrefix(raw, "item"))
			return int32(n), err == nil
		})
		t.Cleanup(release)
		return s
	}
	for _, retention := range []time.Duration{0, 2 * window * time.Millisecond} {
		late, restarted := fresh.NewFeed(retention), fresh.NewFeed(retention)
		got := state(late) // held from before the read, as by a gateway that serves
		read := make(chan struct{})
		_, stop := follow(late, topic(), nil, api.New(nil, history.NewMemory(0), discard), discard, func() { close(read) })
		select {
		case <-read:
		case <-time.After(20 * time.Second):
			t.Fatal("the topic is not read after 20 s")
		}
		stop()
		if _, err := catchUp(topic(), restarted); err != nil {
			t.Fatal(err)
		}
		want := state(restarted)
		from := int64(base)
		if retention > 0 { // earlier reads lack what is dropped
			from += 600
		}
		of := func(s *fresh.State, ts int64) string {
			out := fmt.Sprint(s.Popular(ts, window, 12), s.BestSellers(ts, window, 12))
			for i := range int32(bundletest.Items) {
				first, ok := s.First(i+1, ts)
				out += fmt.Sprint(" ", s.Row(i+1, ts, 12), s.Count(i+1, ts-window, ts), first, ok)
			}
			return out
		}
		for ts := from; ts < base+700; ts += 7 {
			if g, w := of(got, ts), of(want, ts); g != w {
				t.Fatalf("retention %v, at %d:\n%s after the late read,\n%s after a restart", retention, ts-base, g, w)
			}
		}
	}
}

// heldStore takes no event until it is let go.
type heldStore struct {
	history.Store
	let chan error
}

func (s heldStore) Append(ctx context.Context, events []history.Event) error {
	return errors.Join(<-s.let, s.Store.Append(ctx, events))
}

// What waits for Valkey at a start has a bound, or it holds as much memory as
// the shop has orders, and is a copy, which does not keep its file's events
// (D335).
func TestWhatWaitsForValkeyIsBounded(t *testing.T) {
	memory, let, added := history.NewMemory(0), make(chan error), make(chan bool, 3*waiting)
	store, stored := inBackground(heldStore{memory, let})
	file := make([]history.Event, 3*waiting)
	for i := range file {
		file[i] = history.Event{ID: uint64(i), User: "u", Item: "i", TS: int64(i + 1)}
	}
	go func() {
		defer close(added)
		for i := range file {
			if err := store.Append(t.Context(), file[i:i+1]); err != nil {
				t.Error(err)
			}
			file[i].User = "another" // what is appended is no part of the file any more
			added <- true
		}
	}()
	time.Sleep(50 * time.Millisecond)
	if n := len(added); n != waiting+1 { // and the one that the store is taking
		t.Errorf("%d appends wait, want %d", n, waiting+1)
	}
	close(let)
	for n := 0; n < 3*waiting; n++ {
		<-added
	}
	if err := stored(); err != nil {
		t.Fatal(err)
	}
	if items, _, err := memory.Before(t.Context(), "u", 1000, 1000); err != nil || len(items) != len(file) {
		t.Errorf("the store has %d of %d events: %v", len(items), len(file), err)
	}
}

// A start goes on while Valkey takes the -preload files, and serves once it
// has all of them, or ends with its error.
func TestTheStartWaitsForValkeyOnceAtItsEnd(t *testing.T) {
	for _, want := range []error{nil, errors.New("full")} {
		memory, let := history.NewMemory(0), make(chan error)
		store, stored := inBackground(heldStore{memory, let})
		for ts := range int64(3) {
			if err := store.Append(t.Context(), []history.Event{{ID: uint64(ts), User: "u", Item: "i", TS: ts + 1}}); err != nil {
				t.Fatal(err)
			}
		}
		ended := make(chan error, 1)
		go func() { ended <- stored() }()
		select {
		case err := <-ended:
			t.Fatalf("it did not wait for the store and gave %v", err)
		case <-time.After(20 * time.Millisecond):
		}
		let <- nil
		let <- want
		if want == nil {
			let <- nil
		}
		if err := <-ended; !errors.Is(err, want) {
			t.Fatalf("got %v, want %v", err, want)
		}
		if items, _, err := memory.Before(t.Context(), "u", 10, 10); err != nil || (want == nil && len(items) != 3) {
			t.Fatalf("the store has %d of 3 events: %v", len(items), err)
		}
	}
}
