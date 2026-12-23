package api

import (
	"fmt"
	"net/http"
	"reflect"
	"strings"
	"testing"

	"github.com/sHyanorn/recserve/internal/recommend"
	"github.com/sHyanorn/recserve/internal/stock"
)

// The list of the items out of stock takes them out of the next answers and
// gives them back, before and after a swap. The answer to a change counts what
// is on the list, names what the bundle does not hold, and says that a gateway
// without Valkey keeps the list for itself.
func TestOutOfStock(t *testing.T) {
	s, api, admin, logs := swapServer(t) // popular d, c in v1 and a, b in v2, which holds e in place of d
	s.Stock = stock.New(nil)
	p, release, err := s.Live.Acquire()
	if err != nil {
		t.Fatal(err)
	}
	p.Stock = s.Stock
	release()
	prepare := s.Prepare
	s.Prepare = func(dir string) (*recommend.Pipeline, error) {
		p, err := prepare(dir)
		if err == nil {
			p.Stock = s.Stock
		}
		return p, err
	}
	const local = "without -valkey-addr the list is in this gateway's memory: send it to every gateway, and again after each start"
	many := make([]string, 12)
	for i := range many {
		many[i] = fmt.Sprintf(`"x%02d"`, i)
	}
	var first []any
	for i := range maxNamed {
		first = append(first, fmt.Sprintf("x%02d", i))
	}
	for _, c := range []struct {
		body    string
		want    map[string]any
		answers string // the items for a stranger, then those of c's page
	}{
		{`{"items":["d"]}`, map[string]any{"items": 1.0, "previous_items": 0.0, "unknown_items": 0.0}, "c, b a"},
		{`{"add":["c","zz","zz"]}`, map[string]any{"items": 3.0, "previous_items": 1.0, "unknown_items": 1.0, "unknown": []any{"zz"}}, ", b a"},
		{`{"add":["b"],"remove":["d","yy"]}`, map[string]any{"items": 3.0, "previous_items": 3.0, "unknown_items": 1.0, "unknown": []any{"yy"}}, "d, a d"},
		{`{"items":[` + strings.Join(many, ",") + `]}`, map[string]any{"items": 12.0, "previous_items": 3.0, "unknown_items": 12.0, "unknown": first}, "d c, b a d"},
		{`{"items":["a"]}`, map[string]any{"items": 1.0, "previous_items": 12.0, "unknown_items": 0.0}, "d c, b d"},
		{"swap", nil, "b, b e"},
		{`{"items":[]}`, map[string]any{"items": 0.0, "previous_items": 1.0, "unknown_items": 0.0}, "a b, b a e"},
	} {
		if c.body == "swap" {
			if code, out := post(t, admin.URL+"/v1/admin/swap", `{"bundle":"v2"}`); code != http.StatusOK {
				t.Fatalf("swap: %d %v", code, out)
			}
		} else {
			c.want["warning"] = local
			if code, out := post(t, admin.URL+"/v1/admin/out-of-stock", c.body); code != http.StatusOK || !reflect.DeepEqual(out, c.want) {
				t.Fatalf("%s: %d %v, want %v", c.body, code, out, c.want)
			}
		}
		var got []string
		for _, ask := range [][2]string{{"/v1/recommend", `{"user_id":"nobody","k":4}`}, {"/v1/similar", `{"item_id":"c","k":4}`}} {
			code, out := post(t, api.URL+ask[0], ask[1])
			if code != http.StatusOK {
				t.Fatalf("%s: %d %v", ask[0], code, out)
			}
			var ids []string
			for _, it := range out["items"].([]any) {
				ids = append(ids, it.(map[string]any)["id"].(string))
			}
			got = append(got, strings.Join(ids, " "))
		}
		if answers := strings.Join(got, ", "); answers != c.answers {
			t.Errorf("after %s: %q, want %q", c.body, answers, c.answers)
		}
	}
	if want := `msg="the list of items out of stock changed" items=0 previous_items=1 unknown_items=0`; !strings.Contains(logs.String(), want) {
		t.Errorf("the log lacks %q", want)
	}
	var long strings.Builder
	for i := range stock.Max {
		fmt.Fprintf(&long, `"y%d",`, i)
	}
	want := "the list can hold 100000 items, and it would hold 100001: build a bundle without the items that stay out"
	if code, out := post(t, admin.URL+"/v1/admin/out-of-stock", `{"items":[`+long.String()+`"x"]}`); code != http.StatusBadRequest || out["error"] != want {
		t.Errorf("a list too long: %d %v, want 400 and %q", code, out, want)
	}
}
