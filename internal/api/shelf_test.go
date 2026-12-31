package api

import (
	"encoding/json"
	"fmt"
	"io"
	"log/slog"
	"math/rand/v2"
	"net/http"
	"net/http/httptest"
	"slices"
	"strings"
	"testing"
	"time"

	"github.com/sHyanorn/recserve/internal/bundle"
	"github.com/sHyanorn/recserve/internal/history"
	"github.com/sHyanorn/recserve/internal/recommend"
	"github.com/sHyanorn/recserve/internal/vec"
)

// shelfPost asks the shelf's handler and requires that a page on any site may
// read the answer.
func shelfPost(t *testing.T, h http.Handler, body string) (int, string) {
	t.Helper()
	w := httptest.NewRecorder()
	h.ServeHTTP(w, httptest.NewRequest(http.MethodPost, "/v1/shelf", strings.NewReader(body)))
	if got := w.Header().Get("Access-Control-Allow-Origin"); got != "*" {
		t.Errorf("%s: Access-Control-Allow-Origin %q, want *", truncate(body), got)
	}
	return w.Code, strings.TrimSpace(w.Body.String())
}

// Purchases that the request brings count as the same ones in the store do
// (D405): in any order, each once however often it is named, none older than
// the retention, and one after the server's clock too. With each at a time of
// its own the shelf has the items of /v1/recommend in their order. Of several
// at one time the store's order hangs on the user's ID, so there both must
// have read the same purchases.
func TestShelfAnswersAsFromTheStore(t *testing.T) {
	const now, day, items = int64(1_700_000_001_000), int64(24 * time.Hour / time.Millisecond), 60
	r := rand.New(rand.NewPCG(1, 2))
	names, rows := []string{""}, make([]float32, 4*(items+1))
	var popular []int32
	for i := range int32(items) {
		names, popular = append(names, fmt.Sprintf("thing-%02d", i+1)), append(popular, i+1)
		for d := range 4 {
			rows[4*(i+1)+int32(d)] = float32(r.NormFloat64())
		}
	}
	m, err := vec.NewMatrix(4, rows)
	if err != nil {
		t.Fatal(err)
	}
	b := bundle.New(bundle.Manifest{ModelVersion: "v1", ItemCount: items, Dim: 4, MaxSeqLen: 3}, names, m, nil, nil, popular)
	const retention = 100 * 24 * time.Hour
	store := history.NewMemory(retention)
	s := New(live(t, b, store), store, slog.New(slog.DiscardHandler))
	s.Now, s.Retention = func() time.Time { return time.UnixMilli(now) }, retention
	h, shelf := s.Handler(), s.ShelfHandler()
	for u := range 200 {
		user, together := fmt.Sprintf("u%d", u), u%2 == 1
		var bought []Bought
		for n := range int64(1 + r.IntN(12)) {
			// None is in the half day before the retention ends, since a store that holds a later event than now may have dropped it.
			b := Bought{names[1+r.IntN(items)], now - r.Int64N(150)*day - r.Int64N(day/2)}
			if n == 3 {
				b.TS = now + day/2
			}
			bought = append(bought, b)
			if together {
				bought = append(bought, Bought{names[1+r.IntN(items)], b.TS})
			}
		}
		bought = append(bought, bought[0])
		r.Shuffle(len(bought), func(i, j int) { bought[i], bought[j] = bought[j], bought[i] })
		evs := make([]map[string]any, len(bought))
		for i, b := range bought {
			evs[i] = map[string]any{"user_id": user, "item_id": b.ItemID, "ts": b.TS}
		}
		body, err := json.Marshal(map[string]any{"bought": bought})
		if err != nil {
			t.Fatal(err)
		}
		events, err := json.Marshal(map[string]any{"events": evs})
		if err != nil {
			t.Fatal(err)
		}
		if w, _ := serve(h, "/v1/events", string(events), ""); w.Code != http.StatusAccepted {
			t.Fatalf("events: %d %s", w.Code, w.Body)
		}
		if together {
			req, err := parseShelf(strings.NewReader(string(body)), now, retention)
			if err != nil {
				t.Fatal(err)
			}
			read := func(from history.Store, user string) []string {
				ids, times, err := from.Before(t.Context(), user, history.Open(now), recommend.MaxRecent)
				if err != nil {
					t.Fatal(err)
				}
				for i := range ids {
					ids[i] = fmt.Sprint(times[i], ids[i])
				}
				slices.Sort(ids)
				return ids
			}
			if got, want := read(req.Bought, req.User), read(store, user); !slices.Equal(got, want) {
				t.Fatalf("the shelf read %v, and the store holds %v", got, want)
			}
			continue
		}
		w, _ := serve(h, "/v1/recommend", fmt.Sprintf(`{"user_id":%q,"k":20}`, user), "")
		var stored struct{ Items []recommend.Item }
		if err := json.Unmarshal(w.Body.Bytes(), &stored); err != nil || len(stored.Items) != shelfItems {
			t.Fatalf("%d %s: %v", w.Code, w.Body, err)
		}
		want := ShelfResponse{Items: []string{}}
		for _, it := range stored.Items {
			want.Items = append(want.Items, it.ID)
		}
		var got ShelfResponse
		if code, out := shelfPost(t, shelf, string(body)); code != http.StatusOK || json.Unmarshal([]byte(out), &got) != nil || !slices.Equal(got.Items, want.Items) {
			t.Fatalf("%s: %d %s, want %v", body, code, out, want.Items)
		}
	}
}

// What a stranger can do on the shelf's listener (D405, D406): get item IDs and
// nothing else for purchases that they name. No field takes a customer, no stored
// history is read, no other route is there, and what is too much or out of
// bounds is refused whole.
func TestShelfTellsAStrangerNothing(t *testing.T) {
	s := degradedServer(t, failingStore{history.NewMemory(0)}, io.Discard)
	s.Now = func() time.Time { return time.UnixMilli(1_700_000_001_000) }
	s.Token = testToken // of the other listener
	s.Handler()
	h := s.ShelfHandler()
	const a = `{"item_id":"a","ts":1700000000000}`
	many := func(n int) string { return `{"bought":[` + strings.TrimSuffix(strings.Repeat(a+",", n), ",") + `]}` }
	for body, want := range map[string]string{
		`{}`:                      `{"items":["d","c"]}`, // the best sellers
		`{"bought":[]}`:           `{"items":["d","c"]}`,
		`{"bought":[` + a + `]}`:  `{"items":["b","c","d"]}`,
		many(recommend.MaxRecent): `{"items":["b","c","d"]}`,
		`{"bought":[{"item_id":"gone","ts":1700000000000}]}`: `{"items":["d","c"]}`,
	} {
		if code, got := shelfPost(t, h, body); code != http.StatusOK || got != want {
			t.Errorf("%s: %d %s, want 200 %s", truncate(body), code, got, want)
		}
	}
	for _, body := range []string{
		`{"user_id":"u"}`,
		`{"bought":[{"item_id":"a","ts":1700000000000,"user_id":"u"}]}`,
		`{"bought":[],"own":5}`,
		`{"bought":[],"k":100}`,
		many(recommend.MaxRecent + 1),
		`{"bought":[{"item_id":"a","ts":1700000000}]}`,    // seconds
		`{"bought":[{"item_id":"a","ts":1700086401001}]}`, // over a day ahead
		`{"bought":[{"item_id":"a"}]}`,
		`{"bought":[{"item_id":"","ts":1700000000000}]}`,
		`{"bought":[["a",1700000000000]]}`,
		`{"bought":[],"category":""}`,
		``,
	} {
		if code, got := shelfPost(t, h, body); code != http.StatusBadRequest {
			t.Errorf("%s: %d %s, want 400", truncate(body), code, got)
		}
	}
	for _, r := range []*http.Request{
		httptest.NewRequest(http.MethodGet, "/v1/shelf", nil),
		httptest.NewRequest(http.MethodGet, "/metrics", nil),
		httptest.NewRequest(http.MethodPost, "/v1/recommend", strings.NewReader(recommendBody)),
		httptest.NewRequest(http.MethodPost, "/v1/similar", strings.NewReader(`{"item_id":"a","k":1}`)),
		httptest.NewRequest(http.MethodPost, "/v1/events", strings.NewReader(eventsBody)),
		httptest.NewRequest(http.MethodPost, "/v1/admin/swap", strings.NewReader(`{"bundle":"v2"}`)),
	} {
		w := httptest.NewRecorder()
		if h.ServeHTTP(w, r); w.Code != http.StatusNotFound && w.Code != http.StatusMethodNotAllowed {
			t.Errorf("%s %s: %d %s, want 404 or 405", r.Method, r.URL, w.Code, w.Body)
		}
	}
	s.Limits = Limits{Rate: 1}
	s.Handler() // which makes the limits that both share
	shelfPost(t, h, `{}`)
	if code, _ := shelfPost(t, h, `{}`); code != http.StatusServiceUnavailable {
		t.Errorf("over the rate: %d, want 503", code)
	}
}
