package api

import (
	"context"
	"crypto/hmac"
	"crypto/sha256"
	"encoding/hex"
	"fmt"
	"io"
	"net/http"
	"strconv"
	"strings"

	"github.com/sHyanorn/recserve/internal/events"
	"github.com/sHyanorn/recserve/internal/history"
	"github.com/sHyanorn/recserve/internal/recommend"
)

// shelfItems is the length of a shelf's answer: a page of a Shopify theme
// looks up at most 20 products by their handles (all_products).
const shelfItems = 20

// maxBought bounds the purchases of a shelf request: a theme sees at most
// 50 orders and 50 lines of each.
const maxBought = 50 * 50

// maxShelfBody bounds a shelf request's body, which anybody can send: 2,500
// purchases have 52 bytes each in it.
const maxShelfBody = 128 << 10

const routeShelf = "shelf"

// ShelfRequest is the body of POST /v1/shelf: what somebody bought, and no
// word of who it is.
type ShelfRequest struct {
	// Bought is the purchases as the theme signed them, "handle:time
	// handle:time", the time in seconds since the Unix epoch.
	Bought string `json:"bought,omitempty"`
	// Signature is the HMAC-SHA256 of Bought's bytes with ShelfKey, in hex.
	Signature string  `json:"signature,omitempty"`
	Category  *string `json:"category,omitempty"`
	// Item is the one whose page the shelf is on. It needs no signature, since
	// it counts only if nothing is read of the purchases (D443, D432).
	Item string `json:"item,omitempty"`
}

// What a shelf request's signature was, as recserve_shelf_requests_total
// counts it. Purchases that are not verified count for nothing (D411).
const (
	shelfVerified = "verified"
	shelfUnsigned = "unsigned"
	shelfWrong    = "wrong" // or the gateway has no key
)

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
	mux.Handle("POST /v1/shelf", s.instrument(routeShelf, s.shelf))
	return mux
}

// shelf answers a browser on any site, since the answer is nobody's.
func (s *Server) shelf(w http.ResponseWriter, r *http.Request) error {
	w.Header().Set("Access-Control-Allow-Origin", "*")
	resp, err := s.answer(w, r, s.parseShelf)
	if err != nil {
		return err
	}
	out := ShelfResponse{Items: make([]string, len(resp.Items))}
	for i, it := range resp.Items {
		out.Items[i] = it.ID
	}
	return writeJSON(w, http.StatusOK, out)
}

// signed reports what in's signature is. It reads nothing of the purchases.
func (s *Server) signed(in ShelfRequest) string {
	if in.Signature == "" {
		return shelfUnsigned
	}
	mac := hmac.New(sha256.New, []byte(s.ShelfKey))
	mac.Write([]byte(in.Bought))
	if got, err := hex.DecodeString(in.Signature); err != nil || s.ShelfKey == "" || !hmac.Equal(got, mac.Sum(nil)) {
		return shelfWrong
	}
	return shelfVerified
}

// parseShelf decodes and validates a shelf request. Purchases that the shop
// has not signed are left out before they are read, so the answer is that of
// a request without any (D411). The others go through a store of this request
// alone, so that the same ones count as in the stored histories: the latest,
// each once, and none older than the retention.
func (s *Server) parseShelf(r io.Reader, now int64) (recommend.Request, error) {
	const who = "visitor"
	var in ShelfRequest
	if err := decode(r, &in); err != nil {
		return recommend.Request{}, err
	}
	signed := s.signed(in)
	s.shelfRequests.WithLabelValues(signed).Inc()
	if signed != shelfVerified {
		in.Bought = ""
	}
	lines := strings.Fields(in.Bought)
	if len(lines) > maxBought {
		return recommend.Request{}, badRequest(fmt.Errorf("bought must hold at most %d purchases", maxBought))
	}
	evs := make([]events.Event, len(lines))
	for i, line := range lines {
		item, at, _ := strings.Cut(line, ":")
		seconds, err := strconv.ParseInt(at, 10, 40) // which no multiplication by 1,000 overflows
		if err != nil {
			return recommend.Request{}, badRequest(fmt.Errorf("purchase %d: want handle:time, the time in seconds", i))
		}
		evs[i] = events.Event{UserID: who, ItemID: item, TS: seconds * 1000}
	}
	if err := checkEvents(evs, now); err != nil {
		return recommend.Request{}, err
	}
	bought := history.NewMemory(s.Retention)
	if err := bought.Append(context.Background(), events.History(evs)); err != nil {
		return recommend.Request{}, err
	}
	req := recommend.Request{User: who, K: shelfItems, TS: now, Now: true, Bought: bought, Beside: in.Item}
	var err error
	req.Category, err = category(in.Category)
	return req, err
}
