package apitoken

import (
	"os"
	"path/filepath"
	"strings"
	"testing"
)

func write(t *testing.T, content string) string {
	t.Helper()
	path := filepath.Join(t.TempDir(), "token")
	if err := os.WriteFile(path, []byte(content), 0o600); err != nil {
		t.Fatal(err)
	}
	return path
}

// One trailing "\n" or "\r\n" is dropped, as an editor or echo leaves it.
// A token then empty, or holding whitespace or a control character, is
// refused with an error that names the file and not the token (D086).
func TestRead(t *testing.T) {
	for _, content := range []string{"s3cret", "s3cret\n", "s3cret\r\n"} {
		if got, err := Read(write(t, content)); got != "s3cret" || err != nil {
			t.Errorf("%q: %q, %v; want s3cret", content, got, err)
		}
	}
	for _, content := range []string{"", "\n", "\r\n", "s3 cret", "s3cret \n", "\ts3cret", "s3cret\n\n", "s3cret\r", "s3\x00cret", "s3cret\u00a0"} {
		path := write(t, content)
		got, err := Read(path)
		if err == nil || got != "" || !strings.Contains(err.Error(), path) || strings.Contains(err.Error(), "s3") {
			t.Errorf("%q: %q, %v; want an error naming the file and not the token", content, got, err)
		}
	}
	missing := filepath.Join(t.TempDir(), "none")
	if _, err := Read(missing); err == nil || !strings.Contains(err.Error(), missing) {
		t.Errorf("a missing file: %v", err)
	}
}
