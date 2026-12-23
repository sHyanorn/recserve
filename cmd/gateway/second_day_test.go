package main

import (
	"bytes"
	"fmt"
	"io"
	"log/slog"
	"net/http"
	"net/http/httptest"
	"os"
	"slices"
	"strings"
	"syscall"
	"testing"
	"time"

	"github.com/sHyanorn/recserve/internal/api"
	"github.com/sHyanorn/recserve/internal/bundle/bundletest"
	"github.com/sHyanorn/recserve/internal/experiment"
	"github.com/sHyanorn/recserve/internal/history"
	"github.com/sHyanorn/recserve/internal/recommend"
	"github.com/sHyanorn/recserve/internal/shard"
)

// A shop's second export holds a week more, in which u, a returning
// customer, bought item7 and v, a new one, item9, both within the 7 days up
// to its newest event. A gateway swapped to the
// bundle built from it still has the first export's histories: it recommends
// both items to their buyers, and the answer to the swap and the log say
// that the histories lack that week. Once the export's files are loaded, by
// docs/RUNNING.md's routine, neither gets the item and v is known. A gateway
// started on the new bundle with the old files says the same in its log, and
// one started with the new files does not (D095). Both log the date at which
// the bundle's data ends (D104).
func TestASecondExport(t *testing.T) {
	const day = 86_400_000
	first := []history.Event{{User: "u", Item: "item2", TS: 1_700_000_000_000}, {User: "w", Item: "item5", TS: 1_700_000_100_000}}
	second := append(slices.Clone(first), history.Event{User: "u", Item: "item7", TS: first[1].TS + 6*day}, history.Event{User: "v", Item: "item9", TS: first[1].TS + 7*day})
	builtTo := func(ts int64) bundletest.Edit {
		return func(_ map[string][]byte, m map[string]any) { m["newest_event_ts"], m["last_week_events"] = ts, 2 }
	}
	const lacks = "the bundle was built from 2 events of the 7 days up to 2023-11-21T22:15:00Z, and this gateway holds 0 of those days"
	for _, c := range []struct {
		name   string
		window bundletest.Edit
	}{
		{"the stream state", func(_ map[string][]byte, m map[string]any) {
			m["stream"] = map[string]any{"popular_window_ms": 30 * day}
		}},
		{"histories alone", func(map[string][]byte, map[string]any) {}},
	} {
		t.Run(c.name, func(t *testing.T) {
			oldFile, newFile := writeSplit(t, first...), writeSplit(t, second...)
			oldBundle := bundletest.Write(t, c.window, builtTo(first[1].TS))
			newBundle := bundletest.Write(t, bundletest.Variant(t, 3), c.window, builtTo(second[3].TS))
			var logged bytes.Buffer
			url, admin, stop := runWithAdmin(t, &logged, oldBundle, oldFile)
			offered := func(user, item string) (has, known bool) {
				code, out := post(t, url+"/v1/recommend", fmt.Sprintf(`{"user_id":%q,"k":12,"ts":%d}`, user, second[3].TS+1))
				if code != http.StatusOK {
					t.Fatalf("recommend: %d %v", code, out)
				}
				for _, it := range out["items"].([]any) {
					has = has || it.(map[string]any)["id"] == item
				}
				return has, out["coverage"] != nil
			}

			// One event sent since, as README.md does, hides nothing.
			if code, out := post(t, url+"/v1/events", fmt.Sprintf(`{"events":[{"user_id":"w","item_id":"item4","ts":%d}]}`, second[3].TS+1)); code != http.StatusAccepted {
				t.Fatalf("events: %d %v", code, out)
			}
			code, out := post(t, admin+"/v1/admin/swap", fmt.Sprintf(`{"bundle":%q}`, newBundle))
			if code != http.StatusOK {
				t.Fatalf("swap: %d %v", code, out)
			}
			if got, _ := out["warning"].(string); !strings.HasPrefix(got, lacks) {
				t.Errorf("the answer to the swap says %q, want %q", got, lacks)
			}
			if has, _ := offered("u", "item7"); !has {
				t.Fatal("u was not offered item7 before the new files were loaded, so this test shows nothing")
			}
			body := fmt.Sprintf(`{"files":[%q]}`, newFile)
			if code, out := post(t, admin+"/v1/admin/preload", body); code != http.StatusOK || out["events"] != 4.0 {
				t.Fatalf("preload: %d %v, want the 4 events of the file", code, out)
			}
			for user, item := range map[string]string{"u": "item7", "v": "item9"} {
				if has, known := offered(user, item); has || !known {
					t.Errorf("%s, who bought %s in the new week: offered it %v, known %v", user, item, has, known)
				}
			}
			// Back to the old bundle, whose data ends earlier, and to the new one
			// again: no event is lacking now.
			for _, to := range []struct{ dir, warning string }{
				{oldBundle, "the bundle's data ends at 2023-11-14T22:15:00Z, before that of the bundle it replaces, which ends at 2023-11-21T22:15:00Z"},
				{newBundle, ""},
			} {
				code, out := post(t, admin+"/v1/admin/swap", fmt.Sprintf(`{"bundle":%q}`, to.dir))
				if got, _ := out["warning"].(string); code != http.StatusOK || !strings.HasPrefix(got, to.warning) || to.warning == "" && got != "" || strings.Contains(got, "was built from") {
					t.Errorf("a swap after the files were loaded: %d %v, want the warning %q alone", code, out, to.warning)
				}
			}
			if code, out := post(t, admin+"/v1/admin/preload", `{"files":["none.csv.gz"]}`); code != http.StatusUnprocessableEntity {
				t.Errorf("a file that is not there: %d %v", code, out)
			}
			stop()
			if n := strings.Count(logged.String(), lacks); n != 1 {
				t.Errorf("the gateway logged the warning %d times, want once:\n%s", n, logged.String())
			}

			for file, want := range map[string]int{oldFile: 1, newFile: 0} {
				logged.Reset()
				_, _, stop := runWithAdmin(t, &logged, newBundle, file)
				stop()
				if !strings.Contains(logged.String(), "newest_event=2023-11-21T22:15:00Z") {
					t.Errorf("the gateway does not log where its bundle's data ends:\n%s", logged.String())
				}
				if n := strings.Count(logged.String(), lacks); n != want {
					t.Errorf("started on the new bundle, the gateway logged the warning %d times, want %d:\n%s", n, want, logged.String())
				}
			}
		})
	}
}

// runWithAdmin runs the gateway on the bundle dir and the -preload files
// preload, logging to w, until it is ready, and returns the URLs of its API
// and its admin API and the function that stops it, after which w is read.
func runWithAdmin(t *testing.T, w io.Writer, dir, preload string) (url, admin string, stop func()) {
	t.Helper()
	addrs := make([]string, 2)
	for i := range addrs {
		s := httptest.NewServer(nil)
		addrs[i] = s.Listener.Addr().String()
		s.Close()
	}
	done := make(chan error, 1)
	go func() {
		done <- run(slog.New(slog.NewTextHandler(w, nil)), addrs[0], addrs[1], dir, "", preload, "", "", "", 2*time.Second, shard.DefaultConfig, "", 0, time.Minute,
			recommend.Budgets{}, 0, time.Minute, 5*time.Second, 0, experiment.None(), false, false, 0, api.Limits{}, "")
	}()
	url, admin = "http://"+addrs[0], "http://"+addrs[1]
	for deadline := time.Now().Add(20 * time.Second); ; time.Sleep(20 * time.Millisecond) {
		resp, err := http.Get(url + "/readyz")
		if err == nil && resp.Body.Close() == nil && resp.StatusCode == http.StatusOK {
			break
		}
		if time.Now().After(deadline) {
			t.Fatal("the gateway is not ready")
		}
	}
	return url, admin, func() {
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
