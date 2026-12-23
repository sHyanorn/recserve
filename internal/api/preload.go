package api

import (
	"errors"
	"net/http"
)

// PreloadRequest is the body of POST /v1/admin/preload.
type PreloadRequest struct {
	Files []string `json:"files"` // split files on the gateway's file system
}

// PreloadResponse reports the files loaded.
type PreloadResponse struct {
	Events int `json:"events"` // the files' rows, those held before among them
}

// preload adds the events of split files to the histories: 422 if a file
// cannot be read or the store refuses its events. Those before it are then
// loaded, and asking again is safe, as an event held is left as it is.
func (s *Server) preload(w http.ResponseWriter, r *http.Request) error {
	var in PreloadRequest
	if err := decode(r.Body, &in); err != nil {
		return err
	}
	if len(in.Files) == 0 {
		return badRequest(errors.New("files is required"))
	}
	if s.Preload == nil {
		return httpError{http.StatusNotImplemented, errors.New("preloads are not configured")}
	}
	n, err := s.Preload(in.Files)
	if err != nil {
		s.Log.Warn("preload failed", "files", in.Files, "err", err)
		return httpError{http.StatusUnprocessableEntity, err}
	}
	return writeJSON(w, http.StatusOK, PreloadResponse{Events: n})
}
