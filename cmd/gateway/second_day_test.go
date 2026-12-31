package main

import (
	"bytes"
	"errors"
	"fmt"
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
	"github.com/sHyanorn/recserve/internal/npy"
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
			newBundle := bundletest.Write(t, bundletest.Variant(t, 3), c.window, builtTo(second[3].TS), func(f map[string][]byte, _ map[string]any) {
				f["popular.npy"] = npy.Encode([]int{2}, nil, []int64{7, 9})
			})
			var logged bytes.Buffer
			url, admin, stop := runWithAdmin(t, &logged, oldBundle, oldFile)
			offered := func(user, item string) (has bool) {
				code, out := post(t, url+"/v1/recommend", fmt.Sprintf(`{"user_id":%q,"k":12,"ts":%d}`, user, second[3].TS+1))
				if code != http.StatusOK {
					t.Fatalf("recommend: %d %v", code, out)
				}
				for _, it := range out["items"].([]any) {
					has = has || it.(map[string]any)["id"] == item
				}
				return has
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
			if !offered("u", "item7") {
				t.Fatal("u was not offered item7 before the new files were loaded, so this test shows nothing")
			}
			body := fmt.Sprintf(`{"files":[%q]}`, newFile)
			if code, out := post(t, admin+"/v1/admin/preload", body); code != http.StatusOK || out["events"] != 4.0 {
				t.Fatalf("preload: %d %v, want the 4 events of the file", code, out)
			}
			for user, item := range map[string]string{"u": "item7", "v": "item9"} {
				if offered(user, item) {
					t.Errorf("%s, who bought %s in the new week, is offered it", user, item)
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
// and its admin API and the function that stops it, after which w is read. A
// start that finds one of its ports taken since is made again on others.
func runWithAdmin(t *testing.T, w *bytes.Buffer, dir, preload string) (url, admin string, stop func()) {
	t.Helper()
	logged, addrs := w.Len(), make([]string, 2)
	for i := range addrs {
		s := httptest.NewServer(nil)
		addrs[i] = s.Listener.Addr().String()
		s.Close()
	}
	done := make(chan error, 1)
	go func() {
		done <- run(slog.New(slog.NewTextHandler(w, nil)), addrs[0], addrs[1], "", dir, "", preload, "", "", "", 2*time.Second, shard.DefaultConfig, "", 0, time.Minute,
			recommend.Budgets{}, 0, time.Minute, 5*time.Second, 0, experiment.None(), false, false, 0, api.Limits{}, "", "")
	}()
	url, admin = "http://"+addrs[0], "http://"+addrs[1]
	for deadline := time.Now().Add(20 * time.Second); ; time.Sleep(20 * time.Millisecond) {
		resp, err := http.Get(url + "/readyz")
		if err == nil && resp.Body.Close() == nil && resp.StatusCode == http.StatusOK {
			break
		}
		select {
		case err := <-done:
			if errors.Is(err, syscall.EADDRINUSE) {
				w.Truncate(logged)
				return runWithAdmin(t, w, dir, preload)
			}
			t.Fatalf("the gateway ended before it was ready: %v", err)
		default:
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

// An export that lost its older half ends as late as a whole one. The
// manifest gives the number of events a bundle was built from and the time of
// the oldest, and the answer to a swap and the log have a warning with both
// if the new bundle has under 90% of the events of the one it replaces, or if
// its data begins later by more than a day over what its end moved. The swap
// is made. An export of the last twelve months, a swap back and a bundle
// without the two numbers give no such warning (D155).
func TestAnExportThatLostOlderOrders(t *testing.T) {
	const day, begin, end = 86_400_000, 1_600_000_000_000, 1_700_000_000_000
	type data struct{ events, oldest, newest int }
	was := data{1000, begin, end}
	written := func(variant int32, d data) string {
		return bundletest.Write(t, bundletest.Variant(t, variant), func(_ map[string][]byte, m map[string]any) {
			m["newest_event_ts"], m["last_week_events"] = d.newest, 0
			if d.events > 0 {
				m["event_count"], m["oldest_event_ts"] = d.events, d.oldest
			}
		})
	}
	var logged bytes.Buffer
	_, admin, stop := runWithAdmin(t, &logged, bundletest.Write(t, bundletest.Variant(t, 3)), writeSplit(t, history.Event{User: "u", Item: "item2", TS: end}))
	const (
		half   = "the bundle was built from an export of 500 events, 50% of the 1000 of the bundle it replaces, and its data begins at 2022-01-15T12:26:40Z, that of the bundle it replaces at 2020-09-13T12:26:40Z: unless you are going back or left orders out on purpose, its export lacks some, so swap back to version "
		fewer  = "the bundle was built from an export of 899 events, 89% of the 1000 of the bundle it replaces: unless "
		later  = "the bundle's data begins at 2020-09-21T12:26:41Z, that of the bundle it replaces at 2020-09-13T12:26:40Z: unless "
		before = "the bundle's data ends at 2023-11-07T22:13:20Z, before that of the bundle it replaces"
	)
	for _, c := range []struct {
		name     string
		was, is  data
		warnings []string
	}{
		{"the older half lost", was, data{500, begin + 489*day, end + 7*day}, []string{half}},
		{"a week more", was, data{1010, begin, end + 7*day}, nil},
		{"the last twelve months, a week on", was, data{990, begin + 7*day, end + 7*day}, nil},
		{"90% of the events", was, data{900, begin, end + 7*day}, nil},
		{"less than 90%", was, data{899, begin, end + 7*day}, []string{fewer}},
		{"a day later than the end moved", was, data{980, begin + 8*day, end + 7*day}, nil},
		{"a second more", was, data{980, begin + 8*day + 1000, end + 7*day}, []string{later}},
		{"back to all orders of a week before", was, data{990, begin, end - 7*day}, []string{before}},
		{"back to twelve months of a week before", was, data{990, begin - 7*day, end - 7*day}, []string{before}},
		{"cut at both ends", was, data{899, begin, end - 7*day}, []string{before, fewer}},
		{"a new bundle without the numbers", was, data{0, 0, end}, nil},
		{"an old bundle without them", data{0, 0, end}, data{10, begin + 90*day, end}, nil},
	} {
		t.Run(c.name, func(t *testing.T) {
			if code, out := post(t, admin+"/v1/admin/swap", fmt.Sprintf(`{"bundle":%q}`, written(4, c.was))); code != http.StatusOK {
				t.Fatalf("swap: %d %v", code, out)
			}
			logged.Reset()
			code, out := post(t, admin+"/v1/admin/swap", fmt.Sprintf(`{"bundle":%q}`, written(5, c.is)))
			if code != http.StatusOK {
				t.Fatalf("swap: %d %v", code, out)
			}
			warning, _ := out["warning"].(string)
			at := 0
			for _, w := range c.warnings {
				i := strings.Index(warning[at:], w)
				if i < 0 || !strings.Contains(logged.String(), w) {
					t.Errorf("the answer says %q and the log\n%swant %q in both", warning, logged.String(), w)
				}
				at += max(i, 0)
			}
			if got := strings.Count(warning, "the bundle's data ") + strings.Count(warning, "the bundle was built from "); got != len(c.warnings) {
				t.Errorf("the answer says %q, want %d warnings", warning, len(c.warnings))
			}
		})
	}
	stop()
}

// A bundle that lacks more than half of the items of the one it replaces, as
// after an export that writes the item IDs another way, gives a warning with
// both numbers, in the answer and in the log (D155). Those that its list for
// sale has left out since the other was built do not count (D174).
func TestASwapToOtherItemIDsWarns(t *testing.T) {
	// The bundle holds item1 to item12, those from the item after kept on with a prefix. Its list for sale lacks unlisted items of its export.
	written := func(kept, unlisted int) string {
		return bundletest.Write(t, func(files map[string][]byte, m map[string]any) {
			m["unlisted_items"] = unlisted
			var ids strings.Builder
			for i := 1; i <= bundletest.Items; i++ {
				if i > kept {
					ids.WriteString("SKU-")
				}
				fmt.Fprintf(&ids, "item%d\n", i)
			}
			files["items.ids"] = []byte(ids.String())
		})
	}
	var logged bytes.Buffer
	whole := written(bundletest.Items, 100)
	_, admin, stop := runWithAdmin(t, &logged, whole, writeSplit(t, history.Event{User: "u", Item: "item2", TS: 1_700_000_000_000}))
	for _, c := range []struct {
		kept, unlisted int
		want           string
	}{
		{6, 100, ""},
		{6, 50, ""},
		{5, 101, ""},
		{0, 111, ""},
		{0, 105, "the bundle lacks 12 of the 12 items"},
		{5, 100, "the bundle lacks 7 of the 12 items of the bundle it replaces: does its export write the item IDs another way? Unless you are going back or changed the items on purpose, swap back to version "},
		{0, 100, "the bundle lacks 12 of the 12 items"},
	} {
		code, out := post(t, admin+"/v1/admin/swap", fmt.Sprintf(`{"bundle":%q}`, written(c.kept, c.unlisted)))
		got, _ := out["warning"].(string)
		if code != http.StatusOK || !strings.HasPrefix(got, c.want) || c.want == "" && got != "" {
			t.Errorf("with %d of 12 items kept and %d unlisted: %d %v, want the warning %q", c.kept, c.unlisted, code, out, c.want)
		}
		if code, out := post(t, admin+"/v1/admin/swap", fmt.Sprintf(`{"bundle":%q}`, whole)); code != http.StatusOK {
			t.Fatalf("swap back: %d %v", code, out)
		}
	}
	stop()                                                                                                                                       // the gateway writes the log until then
	for lacks, want := range map[string]int{"the bundle lacks 6 of": 0, "the bundle lacks 7 of the 12": 3, "the bundle lacks 12 of the 12": 5} { // there and back, or back alone
		if n := strings.Count(logged.String(), lacks); n != want {
			t.Errorf("the log has %q %d times, want %d:\n%s", lacks, n, want, logged.String())
		}
	}
}
