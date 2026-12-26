package api

import (
	"io"
	"log/slog"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"

	"github.com/sHyanorn/recserve/internal/bundle"
	"github.com/sHyanorn/recserve/internal/history"
	"github.com/sHyanorn/recserve/internal/vec"
)

// A category's page gets items of it alone, by name, letter for letter. One the
// bundle does not know is a 404 that names it, one without an item left an empty
// answer, and an empty name is refused. For a customer without a history
// coverage is null, as without a category.
func TestCategory(t *testing.T) {
	m, err := vec.NewMatrix(2, []float32{0, 0, 1, 0, 0.9, 0.1, 0, 1, -1, 0})
	if err != nil {
		t.Fatal(err)
	}
	b := bundle.New(bundle.Manifest{ModelVersion: "v1", ItemCount: 4, Dim: 2, MaxSeqLen: 50}, []string{"", "a", "b", "c", "d"}, m, nil, nil, []int32{4, 3})
	store := history.NewMemory(0)
	if err := store.Append(t.Context(), []history.Event{{ID: 1, User: "u", Item: "a", TS: 200_000_000_000}}); err != nil {
		t.Fatal(err)
	}
	h := New(live(t, b, store), store, slog.New(slog.NewTextHandler(io.Discard, nil))).Handler()
	ask := func(body string, code int, want string) {
		t.Helper()
		w := httptest.NewRecorder()
		h.ServeHTTP(w, httptest.NewRequest(http.MethodPost, "/v1/recommend", strings.NewReader(body)))
		if got := strings.TrimSpace(w.Body.String()); w.Code != code || got != want {
			t.Errorf("%s: %d %s, want %d %s", body, w.Code, got, code, want)
		}
	}
	ask(`{"user_id":"u","k":3,"category":"Toys"}`, 404, `{"error":"the bundle does not know the category: \"Toys\", version v1, which was built from a list without categories"}`)
	b.Categories = map[string]*bundle.Category{"Toys": {Best: []int32{3, 1}, IDs: []int32{1, 3}}, "Toys > Balls": {}}
	const rest = `"arm":"default","ranking":"retrieval","model_version":"v1","degraded":[],`
	ask(`{"user_id":"u","k":3,"category":"Toys"}`, 200, `{"items":[{"id":"c","score":0}],`+rest+`"coverage":{"shards":1,"answered":1}}`)
	ask(`{"user_id":"u","k":3,"own":1,"category":"Toys"}`, 200, `{"items":[{"id":"a","score":1,"own":true},{"id":"c","score":0}],`+rest+`"coverage":{"shards":1,"answered":1}}`)
	ask(`{"user_id":"nobody","k":3,"category":"Toys"}`, 200, `{"items":[{"id":"c","score":1},{"id":"a","score":0.3333333333333333}],`+rest+`"coverage":null}`)
	ask(`{"user_id":"u","k":3,"category":"Toys > Balls"}`, 200, `{"items":[],`+rest+`"coverage":{"shards":1,"answered":1}}`)
	ask(`{"user_id":"u","k":3,"category":"toys"}`, 404, `{"error":"the bundle does not know the category: \"toys\", version v1"}`)
	ask(`{"user_id":"u","k":3,"category":""}`, 400, `{"error":"category is empty; leave it out for items of the whole shop"}`)
}
