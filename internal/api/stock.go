package api

import (
	"context"
	"errors"
	"fmt"
	"net/http"
	"slices"
	"time"

	"github.com/sHyanorn/recserve/internal/stock"
)

const (
	routeOutOfStock = "admin_out_of_stock"
	// maxStockBody bounds the body of a change of the list: stock.Max items
	// of up to 160 bytes.
	maxStockBody = 16 << 20
	// stockTimeout bounds the time Valkey may take to keep the list.
	stockTimeout = 5 * time.Second
	// maxNamed is how many unknown items an answer names.
	maxNamed = 10
)

// OutOfStockRequest is the body of POST /v1/admin/out-of-stock: the whole list,
// or the items to add to it and to take away.
type OutOfStockRequest struct {
	Items  []string `json:"items"`
	Add    []string `json:"add"`
	Remove []string `json:"remove"`
}

// OutOfStockResponse reports the list after a change.
type OutOfStockResponse struct {
	Items    int `json:"items"`          // on the list now
	OldItems int `json:"previous_items"` // before the change
	// Unknown counts the items of the request that the bundle does not hold,
	// which stay on the list for a later one, and Named names the first of them.
	Unknown int      `json:"unknown_items"`
	Named   []string `json:"unknown,omitempty"`
	Warning string   `json:"warning,omitempty"` // that the list is in this gateway alone
}

// outOfStock changes the list of the items that no answer holds (D112): 400 if
// it would be too long, 503 if Valkey does not take it. Asking again is safe.
func (s *Server) outOfStock(w http.ResponseWriter, r *http.Request) error {
	var in OutOfStockRequest
	if err := decode(r.Body, &in); err != nil {
		return err
	}
	if (in.Items == nil) == (in.Add == nil && in.Remove == nil) {
		return badRequest(errors.New("want items, the whole list, or add and remove, the items to add to it and to take away"))
	}
	named := slices.Concat(in.Items, in.Add, in.Remove)
	if slices.Contains(named, "") {
		return badRequest(errors.New("an item is empty"))
	}
	adding := make(map[string]bool, len(in.Add))
	for _, i := range in.Add {
		adding[i] = true
	}
	if i := slices.IndexFunc(in.Remove, func(i string) bool { return adding[i] }); i >= 0 {
		return badRequest(fmt.Errorf("add and remove both name %q", in.Remove[i]))
	}
	if s.Stock == nil {
		return httpError{http.StatusNotImplemented, errors.New("a list of items out of stock is not configured")}
	}
	ctx, cancel := context.WithTimeout(r.Context(), stockTimeout)
	defer cancel()
	var was, is *stock.List
	var err error
	if in.Items != nil {
		was, is, err = s.Stock.Replace(ctx, in.Items)
	} else {
		was, is, err = s.Stock.Update(ctx, in.Add, in.Remove)
	}
	switch {
	case errors.Is(err, stock.ErrTooMany):
		return badRequest(fmt.Errorf("%w: build a bundle without the items that stay out", err))
	case err != nil:
		s.Log.Warn("the list of items out of stock was not changed", "err", err)
		return httpError{http.StatusServiceUnavailable, fmt.Errorf("the list may not have changed, send it again: %w", err)}
	}
	out := OutOfStockResponse{Items: len(is.Items), OldItems: len(was.Items)}
	p, release, err := s.Live.Acquire()
	if err != nil {
		return err
	}
	defer release()
	slices.Sort(named)
	for _, i := range slices.Compact(named) {
		if _, ok := p.Bundle.Lookup(i); !ok {
			if out.Unknown++; out.Unknown <= maxNamed {
				out.Named = append(out.Named, i)
			}
		}
	}
	if s.Stock.Local() {
		out.Warning = "without -valkey-addr the list is in this gateway's memory: send it to every gateway, and again after each start"
	}
	s.Log.Info("the list of items out of stock changed", "items", out.Items, "previous_items", out.OldItems, "unknown_items", out.Unknown)
	return writeJSON(w, http.StatusOK, out)
}
