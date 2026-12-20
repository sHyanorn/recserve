// Package apitoken reads the bearer token of the gateway's /v1 API from
// its file, for the gateway and its clients (D086).
package apitoken

import (
	"fmt"
	"os"
	"strings"
	"unicode"
)

// Read returns the token in the file at path, without one trailing "\n"
// or "\r\n". A token then empty, or holding whitespace or a control
// character, is an error. Errors name the file, never the token.
func Read(path string) (string, error) {
	b, err := os.ReadFile(path)
	if err != nil {
		return "", err
	}
	token := string(b)
	if t, ok := strings.CutSuffix(token, "\n"); ok {
		token = strings.TrimSuffix(t, "\r")
	}
	switch {
	case token == "":
		return "", fmt.Errorf("%s holds no token", path)
	case strings.ContainsFunc(token, func(r rune) bool { return unicode.IsSpace(r) || unicode.IsControl(r) }):
		return "", fmt.Errorf("%s: the token holds whitespace or a control character", path)
	}
	return token, nil
}
