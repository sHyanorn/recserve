package main

import (
	"bytes"
	"context"
	"errors"
	"fmt"
	"log/slog"
	"math/rand/v2"
	"net/http"
	"net/http/httptest"
	"os"
	"slices"
	"strings"
	"syscall"
	"testing"
	"time"

	"github.com/valkey-io/valkey-go"

	"github.com/sHyanorn/recserve/internal/api"
	"github.com/sHyanorn/recserve/internal/bundle/bundletest"
	"github.com/sHyanorn/recserve/internal/experiment"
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
		done <- run(log, listen[0], listen[1], dir, "", preload, "", addr, brokers, 2*time.Second, shard.DefaultConfig, "", 0, time.Minute,
			recommend.Budgets{}, 100, time.Minute, 5*time.Second, 0, experiment.None(), false, false, 0, api.Limits{}, "")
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
// history_unavailable, and /v1/events, which writes to Valkey, answers 503.
// Once Valkey is back, and not before the -preload file is in it, answers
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
		if items, degraded := ask(); !slices.Contains(items, "item3") || !slices.Equal(degraded, []any{"history_unavailable"}) {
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
