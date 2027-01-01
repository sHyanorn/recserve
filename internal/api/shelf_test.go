package api

import (
	"bytes"
	"crypto/hmac"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"fmt"
	"io"
	"log/slog"
	"math/rand/v2"
	"net/http"
	"net/http/httptest"
	"regexp"
	"slices"
	"strings"
	"testing"
	"time"

	"github.com/prometheus/client_golang/prometheus/testutil"

	"github.com/sHyanorn/recserve/internal/bundle"
	"github.com/sHyanorn/recserve/internal/experiment"
	"github.com/sHyanorn/recserve/internal/history"
	"github.com/sHyanorn/recserve/internal/recommend"
	"github.com/sHyanorn/recserve/internal/vec"
)

const shelfKey = "Polina"

// purchase is a line of what somebody bought, its time in seconds.
type purchase struct {
	item string
	at   int64
}

// signedShelf returns the body of a shelf request with bought as a theme sends
// it, signed with key.
func signedShelf(t *testing.T, key string, bought ...purchase) string {
	t.Helper()
	lines := make([]string, len(bought))
	for i, p := range bought {
		lines[i] = fmt.Sprintf("%s:%d", p.item, p.at)
	}
	return signedText(t, key, strings.Join(lines, " "))
}

func signedText(t *testing.T, key, text string) string {
	t.Helper()
	mac := hmac.New(sha256.New, []byte(key))
	mac.Write([]byte(text))
	body, err := json.Marshal(ShelfRequest{Bought: text, Signature: hex.EncodeToString(mac.Sum(nil))})
	if err != nil {
		t.Fatal(err)
	}
	return string(body)
}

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

// Signed purchases that the request brings count as the same ones in the store
// do (D405): in any order, the latest 500, each once however often it is named,
// none older than the retention, and one after the server's clock too. With
// each at a time of its own the shelf has the items of /v1/recommend in their order. Of several
// at one time the store's order hangs on the user's ID, so there both must
// have read the same purchases.
func TestShelfAnswersAsFromTheStore(t *testing.T) {
	const now, day, items = int64(1_700_000_001_000), int64(24 * 60 * 60), 60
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
	s.Now, s.Retention, s.ShelfKey = func() time.Time { return time.UnixMilli(now) }, retention, shelfKey
	h, shelf := s.Handler(), s.ShelfHandler()
	for u := range 200 {
		user, together := fmt.Sprintf("u%d", u), u%2 == 1
		var bought []purchase
		lines := int64(1 + r.IntN(12))
		if u%20 == 0 { // the first 100 of these are older than the latest 500, and only they name the last 30 items
			lines = 600
		}
		for n := range lines {
			// None is in the half day before the retention ends, since a store that holds a later event than now may have dropped it.
			b := purchase{names[1+r.IntN(items)], now/1000 - r.Int64N(150)*day - r.Int64N(day/2)}
			switch {
			case lines == 600 && n < 100:
				b = purchase{names[31+n%30], now/1000 - 60*day - n}
			case lines == 600:
				b = purchase{names[1+n%30], now/1000 - n*3600}
			case n == 3:
				b.at = now/1000 + day/2
			}
			bought = append(bought, b)
			if together {
				bought = append(bought, purchase{names[1+r.IntN(items)], b.at})
			}
		}
		bought = append(bought, bought[0])
		r.Shuffle(len(bought), func(i, j int) { bought[i], bought[j] = bought[j], bought[i] })
		evs := make([]map[string]any, len(bought))
		for i, b := range bought {
			evs[i] = map[string]any{"user_id": user, "item_id": b.item, "ts": b.at * 1000}
		}
		body := signedShelf(t, shelfKey, bought...)
		for part := range slices.Chunk(evs, MaxEvents) {
			events, err := json.Marshal(map[string]any{"events": part})
			if err != nil {
				t.Fatal(err)
			}
			if w, _ := serve(h, "/v1/events", string(events), ""); w.Code != http.StatusAccepted {
				t.Fatalf("events: %d %s", w.Code, w.Body)
			}
		}
		if together {
			req, err := s.parseShelf(strings.NewReader(body), now)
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
		if code, out := shelfPost(t, shelf, body); code != http.StatusOK || json.Unmarshal([]byte(out), &got) != nil || !slices.Equal(got.Items, want.Items) {
			t.Fatalf("%s: %d %s, want %v", truncate(body), code, out, want.Items)
		}
	}
}

// The visitors of a shelf have one name, so an experiment would put them all
// into one arm. They are in none, and its arms do not count them (D483).
func TestShelfTakesNoPartInAnExperiment(t *testing.T) {
	s, _ := testServer(t)
	e, err := experiment.Parse("ranker-v1", "control=retrieval:50,treatment=retrieval:50")
	if err != nil {
		t.Fatal(err)
	}
	s.Experiment = e
	if code, out := shelfPost(t, s.ShelfHandler(), `{}`); code != http.StatusOK {
		t.Fatalf("%d %s", code, out)
	}
	for arm, want := range map[string]float64{"default": 1, "control": 0, "treatment": 0} {
		if n := testutil.ToFloat64(s.armRequests.WithLabelValues(arm, recommend.RankedByRetrieval)); n != want {
			t.Errorf("arm %s counts %v requests, want %v", arm, n, want)
		}
	}
}

// A stranger learns nothing from purchases that they name, though what goes
// with a thing that one customer alone bought is what that customer bought
// (D411). Signed by the shop they give that; without its signature, or with a
// byte, the order or the number of them changed, the answer is to the byte that
// to nobody's, and the same with another key and at a gateway without one.
func TestShelfNeedsTheShopsSignature(t *testing.T) {
	// Only one customer bought the rare thing. They bought harness, lamp and wool too, which no best seller goes with.
	ids := []string{"", "rare", "harness", "lampe-à-huile", "羊毛", "best-1", "best-2"}
	m, err := vec.NewMatrix(2, make([]float32, 2*len(ids)))
	if err != nil {
		t.Fatal(err)
	}
	cooc, counts := make([]int32, bundle.CoocWidth*len(ids)), make([]float32, bundle.CoocWidth*len(ids))
	copy(cooc[bundle.CoocWidth:], []int32{2, 3, 4})
	copy(counts[bundle.CoocWidth:], []float32{3, 2, 1})
	b := bundle.New(bundle.Manifest{ModelVersion: "v1", ItemCount: 6, Dim: 2, MaxSeqLen: 50}, ids, m, cooc, counts, []int32{5, 6})
	b.Categories = map[string]*bundle.Category{"Wool": {Best: []int32{4}, IDs: []int32{3, 4}}}
	server := func(key string) http.Handler {
		store := history.NewMemory(0)
		s := New(live(t, b, store), store, slog.New(slog.DiscardHandler))
		s.Now, s.ShelfKey = func() time.Time { return time.UnixMilli(1_700_000_001_000) }, key
		s.Handler()
		return s.ShelfHandler()
	}
	h := server(shelfKey)
	ask := func(h http.Handler, body string) string {
		t.Helper()
		code, got := shelfPost(t, h, body)
		if code != http.StatusOK {
			t.Fatalf("%s: %d %s", body, code, got)
		}
		return got
	}
	// On the page of the lamp, which no row goes with, stand the others of its category and then the best sellers (D443).
	lamps := ask(h, `{"item":"lampe-à-huile"}`)
	if lamps != `{"items":["羊毛","best-1","best-2"]}` {
		t.Fatalf("nobody's shelf beside the lamp: %s", lamps)
	}
	nobodys := ask(h, `{}`)
	if nobodys != `{"items":["best-1","best-2"]}` {
		t.Fatalf("nobody's shelf: %s", nobodys)
	}
	const rare = "rare:1700000000"
	if got := ask(h, signedText(t, shelfKey, rare)); !strings.Contains(got, "harness") || !strings.Contains(got, "lampe-à-huile") || !strings.Contains(got, "羊毛") {
		t.Fatalf("signed by the shop: %s, want what the one other customer bought", got)
	}
	two := signedText(t, shelfKey, rare+" 羊毛:1690000000")
	if got := ask(h, two); !strings.Contains(got, "harness") || strings.Contains(got, "羊毛") {
		t.Fatalf("with a handle beyond ASCII: %s", got)
	}
	for what, body := range map[string]string{
		"no signature":       `{"bought":"` + rare + `"}`,
		"an empty one":       `{"bought":"` + rare + `","signature":""}`,
		"no hex":             `{"bought":"` + rare + `","signature":"yes"}`,
		"another key":        signedText(t, "polina", rare),
		"an empty key":       signedText(t, "", rare),
		"a byte changed":     strings.Replace(two, "1690000000", "1690000001", 1),
		"another order":      strings.Replace(two, rare+" 羊毛:1690000000", "羊毛:1690000000 "+rare, 1),
		"one more":           strings.Replace(two, rare, rare+" harness:1700000000", 1),
		"one less":           strings.Replace(two, " 羊毛:1690000000", "", 1),
		"half the signature": regexp.MustCompile(`"signature":"(.{32}).{32}"`).ReplaceAllString(two, `"signature":"$1"`),
		"what is no list":    `{"bought":"rare","signature":"00"}`,
		"nothing, signed":    signedText(t, shelfKey, ""),
	} {
		if got := ask(h, body); got != nobodys {
			t.Errorf("%s: %s, want %s", what, got, nobodys)
		}
		category := strings.TrimSuffix(body, "}") + `,"category":"Wool"}`
		if got, want := ask(h, category), ask(h, `{"category":"Wool"}`); got != want {
			t.Errorf("%s, in a category: %s, want %s", what, got, want)
		}
		if got := ask(h, strings.TrimSuffix(body, "}")+`,"item":"lampe-à-huile"}`); got != lamps {
			t.Errorf("%s, beside the lamp: %s, want %s", what, got, lamps)
		}
	}
	beside := func(body, item string) string { return ask(h, strings.TrimSuffix(body, "}")+`,"item":"`+item+`"}`) }
	for what, x := range map[string][2]string{
		"an item that the bundle does not know": {beside(`{"bought":""}`, "gone"), nobodys},
		"a category and an item":                {beside(`{"category":"Wool"}`, "best-1"), ask(h, `{"category":"Wool"}`)},
		"signed purchases and an item":          {beside(two, "lampe-à-huile"), ask(h, two)},
	} {
		if x[0] != x[1] {
			t.Errorf("%s: %s, want %s", what, x[0], x[1])
		}
	}
	b.Behind = make([]float32, len(ids)) // too few for any purchase to be read (D420): nobody's shelf beside the lamp, without what they bought (D432)
	if got := beside(signedText(t, shelfKey, rare+" best-1:1690000000"), "lampe-à-huile"); got != `{"items":["羊毛","best-2"]}` {
		t.Errorf("signed purchases of which nothing is read, beside the lamp: %s", got)
	}
	for _, key := range []string{shelfKey, ""} {
		if got := ask(server(""), signedText(t, key, rare)); got != nobodys {
			t.Errorf("signed with %q, at a gateway without a key: %s, want %s", key, got, nobodys)
		}
	}
	// The example of Shopify's page on hmac_sha256, which the theme signs with.
	if body := signedText(t, "Polina", "Polyjuice"); !strings.Contains(body, `"8e0d5d65cff1242a4af66c8f4a32854fd5fb80edcc8aabe9b302b29c7c71dc20"`) {
		t.Errorf("not Shopify's signature: %s", body)
	}
}

// The shelf's listener asks for no token, reads no stored history, takes no
// field for a customer, logs no exposure and has no other route (D405, D406).
// What is out of bounds is refused whole, and each request is counted by its
// signature.
func TestShelfListener(t *testing.T) {
	s := degradedServer(t, failingStore{history.NewMemory(0)}, io.Discard)
	s.Now = func() time.Time { return time.UnixMilli(1_700_000_001_000) }
	var log bytes.Buffer
	s.Token, s.ShelfKey, s.Exposures = testToken, shelfKey, NewExposures(&log)
	s.Handler()
	h := s.ShelfHandler()
	many := func(n int) string {
		return signedText(t, shelfKey, strings.TrimSuffix(strings.Repeat("a:1700000000 ", n), " "))
	}
	for body, want := range map[string]string{
		`{}`: `{"items":["d","c"]}`, // the best sellers
		signedShelf(t, shelfKey, purchase{"a", 1_700_000_000}):    `{"items":["b","c","d"]}`,
		signedShelf(t, shelfKey, purchase{"gone", 1_700_000_000}): `{"items":["d","c"]}`,
		many(maxBought): `{"items":["b","c","d"]}`,
	} {
		if code, got := shelfPost(t, h, body); code != http.StatusOK || got != want {
			t.Errorf("%s: %d %s, want 200 %s", truncate(body), code, got, want)
		}
	}
	for _, body := range []string{
		`{"user_id":"u"}`,
		`{"own":5}`,
		`{"k":100}`,
		`{"bought":["a"]}`,
		`{"category":""}`,
		``,
		many(maxBought + 1),
		signedText(t, shelfKey, "a"),
		signedText(t, shelfKey, ":1700000000"),
		signedShelf(t, shelfKey, purchase{"a", 1_700_000_000_000}), // milliseconds
		signedShelf(t, shelfKey, purchase{"a", 1_700_086_402}),     // over a day ahead
		signedShelf(t, shelfKey, purchase{"a", 1}),
	} {
		if code, got := shelfPost(t, h, body); code != http.StatusBadRequest {
			t.Errorf("%s: %d %s, want 400", truncate(body), code, got)
		}
	}
	shelfPost(t, h, signedText(t, "another", ""))
	if s.Exposures.Close(); log.Len() > 0 {
		t.Errorf("exposures of nobody: %s", log.String())
	}
	s.Exposures = nil
	for signature, want := range map[string]float64{shelfVerified: 9, shelfUnsigned: 2, shelfWrong: 1} {
		if got := testutil.ToFloat64(s.shelfRequests.WithLabelValues(signature)); got != want {
			t.Errorf("%v requests counted as %s, want %v", got, signature, want)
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
