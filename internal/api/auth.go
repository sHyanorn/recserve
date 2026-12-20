package api

import (
	"crypto/sha256"
	"crypto/subtle"
	"errors"
	"net/http"
	"strings"
)

var errUnauthorized = errors.New("unauthorized: the bearer token is missing or wrong")

// authorized returns h behind s.Token, if set (D086): a request without
// the header "Authorization: Bearer <token>", the scheme in any case, is
// answered 401 before its body is read or the admission limits count it.
// The digests of the two tokens are compared in constant time, so the
// time taken tells nothing of the token's bytes or length.
func (s *Server) authorized(h func(http.ResponseWriter, *http.Request) error) func(http.ResponseWriter, *http.Request) error {
	if s.Token == "" {
		return h
	}
	want := sha256.Sum256([]byte(s.Token))
	return func(w http.ResponseWriter, r *http.Request) error {
		scheme, token, _ := strings.Cut(r.Header.Get("Authorization"), " ")
		got := sha256.Sum256([]byte(token))
		if !strings.EqualFold(scheme, "Bearer") || subtle.ConstantTimeCompare(got[:], want[:]) != 1 {
			w.Header().Set("WWW-Authenticate", "Bearer")
			return httpError{http.StatusUnauthorized, errUnauthorized}
		}
		return h(w, r)
	}
}
