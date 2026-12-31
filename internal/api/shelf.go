package api

import (
	"context"
	"fmt"
	"io"
	"net/http"
	"time"

	"github.com/sHyanorn/recserve/internal/events"
	"github.com/sHyanorn/recserve/internal/history"
	"github.com/sHyanorn/recserve/internal/recommend"
)

// shelfItems is the length of a shelf's answer: a page of a Shopify theme
// looks up at most 20 products by their handles (all_products).
const shelfItems = 20

// ShelfRequest is the body of POST /v1/shelf: what somebody bought, and no
// word of who it is.
type ShelfRequest struct {
	Bought   []Bought `json:"bought"`
	Category *string  `json:"category,omitempty"`
}

// Bought is one purchase of a ShelfRequest.
type Bought struct {
	ItemID string `json:"item_id"`
	TS     int64  `json:"ts"` // milliseconds since the Unix epoch
}

// ShelfResponse is the answer: item IDs, the best first, and nothing of how
// they were found.
type ShelfResponse struct {
	Items []string `json:"items"`
}

// ShelfHandler returns the handler of POST /v1/shelf, for a listener of its
// own that may face the internet (D405, D406): it asks for no token, reads no
// stored history and answers nothing else. It shares the limits of Handler,
// which must be called first.
func (s *Server) ShelfHandler() http.Handler {
	mux := http.NewServeMux()
	mux.Handle("POST /v1/shelf", s.instrument("shelf", s.shelf))
	return mux
}

// shelf answers a browser on any site, since the answer is nobody's.
func (s *Server) shelf(w http.ResponseWriter, r *http.Request) error {
	w.Header().Set("Access-Control-Allow-Origin", "*")
	resp, err := s.answer(w, r, func(body io.Reader, now int64) (recommend.Request, error) { return parseShelf(body, now, s.Retention) })
	if err != nil {
		return err
	}
	out := ShelfResponse{Items: make([]string, len(resp.Items))}
	for i, it := range resp.Items {
		out.Items[i] = it.ID
	}
	return writeJSON(w, http.StatusOK, out)
}

// parseShelf decodes and validates a shelf request. The purchases go through
// a store of this request alone, so that the same ones count as in the stored
// histories: each once, and none older than the retention.
func parseShelf(r io.Reader, now int64, retention time.Duration) (recommend.Request, error) {
	const who = "visitor"
	var in ShelfRequest
	if err := decode(r, &in); err != nil {
		return recommend.Request{}, err
	}
	if len(in.Bought) > recommend.MaxRecent {
		return recommend.Request{}, badRequest(fmt.Errorf("bought must hold at most %d purchases", recommend.MaxRecent))
	}
	evs := make([]events.Event, len(in.Bought))
	for i, b := range in.Bought {
		evs[i] = events.Event{UserID: who, ItemID: b.ItemID, TS: b.TS}
	}
	if err := checkEvents(evs, now); err != nil {
		return recommend.Request{}, err
	}
	bought := history.NewMemory(retention)
	if err := bought.Append(context.Background(), events.History(evs)); err != nil {
		return recommend.Request{}, err
	}
	req := recommend.Request{User: who, K: shelfItems, TS: now, Now: true, Bought: bought}
	var err error
	req.Category, err = category(in.Category)
	return req, err
}
