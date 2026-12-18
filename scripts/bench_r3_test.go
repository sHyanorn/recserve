package scripts_test

import (
	"bytes"
	"errors"
	"io/fs"
	"os"
	"os/exec"
	"path/filepath"
	"slices"
	"strings"
	"testing"
)

// r3Bundles runs scripts/bench-r3.sh bundles in a clone of one commit that
// holds the script and, under data, B1's and B1s8's manifests as edit
// changes them, and returns its exit code, its stderr and the record it
// left.
func r3Bundles(t *testing.T, root string, edit func(off, on map[string]string)) (code int, stderr, record string) {
	t.Helper()
	for _, tool := range []string{"bash", "git", "jq"} {
		if _, err := exec.LookPath(tool); err != nil {
			t.Skipf("%s is not installed", tool)
		}
	}
	env := append(os.Environ(), "GIT_CEILING_DIRECTORIES="+filepath.Dir(root), "GIT_AUTHOR_NAME=t", "GIT_AUTHOR_EMAIL=t@example.invalid",
		"GIT_COMMITTER_NAME=t", "GIT_COMMITTER_EMAIL=t@example.invalid", "GIT_CONFIG_GLOBAL=/dev/null", "GIT_CONFIG_NOSYSTEM=1")
	if _, err := os.Stat(filepath.Join(root, ".git")); err != nil {
		script, err := os.ReadFile("bench-r3.sh")
		if err != nil {
			t.Fatal(err)
		}
		write(t, filepath.Join(root, "scripts", "bench-r3.sh"), script)
		for _, args := range [][]string{{"init", "-q"}, {"add", "scripts"}, {"commit", "-q", "-m", "x"}} {
			git := exec.Command("git", args...)
			git.Dir, git.Env = root, env
			if out, err := git.CombinedOutput(); err != nil {
				t.Fatalf("git %v: %v %s", args, err, out)
			}
		}
	}
	shared := `"items.ids": "i1", "items.npy": "n1", "user_encoder.onnx": "u1"`
	off := map[string]string{"version": "aaaa", "stream": "", "sha256": shared}
	on := map[string]string{"version": "bbbb", "stream": `"stream": {"popular_window_ms": 1209600000}, `, "sha256": shared}
	if edit != nil {
		edit(off, on)
	}
	data := filepath.Join(t.TempDir(), "data")
	for _, m := range []map[string]string{off, on} {
		write(t, filepath.Join(data, "bundle", m["version"], "manifest.json"),
			[]byte(`{"model_version": "`+m["version"]+`", `+m["stream"]+`"sha256": {`+m["sha256"]+`}}`+"\n"))
	}
	cmd := exec.Command("bash", filepath.Join(root, "scripts", "bench-r3.sh"), "bundles")
	cmd.Dir, cmd.Env = root, slices.Concat(env, []string{"DATA=" + data, "OFF=" + off["version"], "ON=" + on["version"]})
	var buf bytes.Buffer
	cmd.Stderr = &buf
	err := cmd.Run()
	var exit *exec.ExitError
	if err != nil && !errors.As(err, &exit) {
		t.Fatal(err)
	}
	got, err := os.ReadFile(filepath.Join(root, "bench-results", "g14b", "serving", "versions.txt"))
	if err != nil && !errors.Is(err, fs.ErrNotExist) {
		t.Fatal(err)
	}
	return cmd.ProcessState.ExitCode(), buf.String(), string(got)
}

// The bundles step records B1's and B1s8's versions only if B1 names no
// window, B1s8 names 14 days and both hold the same items, vectors and
// encoder; once recorded, other versions are refused.
func TestR3Bundles(t *testing.T) {
	root := t.TempDir()
	code, stderr, record := r3Bundles(t, root, nil)
	if code != 0 || !strings.HasPrefix(record, "off aaaa\nscan bbbb\nlive bbbb\nsha256 items.ids i1\nsha256 items.npy n1\nsha256 user_encoder.onnx u1\n") {
		t.Fatalf("exit %d, stderr %q, record %q", code, stderr, record)
	}
	code, stderr, again := r3Bundles(t, root, func(off, on map[string]string) { on["version"] = "cccc" })
	if code != 1 || !strings.Contains(stderr, "records other versions") || again != record {
		t.Errorf("other versions: exit %d, stderr %q, record now %q", code, stderr, again)
	}
	for name, c := range map[string]struct {
		edit func(off, on map[string]string)
		want string
	}{
		"B1 with a window":     {func(off, on map[string]string) { off["stream"] = on["stream"] }, "B1, aaaa, names a window"},
		"B1s8 with 7 days":     {func(_, on map[string]string) { on["stream"] = `"stream": {"popular_window_ms": 604800000}, ` }, "does not name a window of 14 days"},
		"other vectors":        {func(_, on map[string]string) { on["sha256"] = strings.Replace(on["sha256"], "n1", "n2", 1) }, "B1 and B1s8 differ in items.npy"},
		"no hashes":            {func(off, on map[string]string) { off["sha256"], on["sha256"] = "", "" }, "B1 and B1s8 differ in items.ids: null, null"},
		"a version not served": {func(off, _ map[string]string) { off["version"] = "" }, "OFF"},
	} {
		t.Run(name, func(t *testing.T) {
			code, stderr, record := r3Bundles(t, t.TempDir(), c.edit)
			if code == 0 || !strings.Contains(stderr, c.want) || record != "" {
				t.Errorf("exit %d, stderr %q, record %q; want a refusal naming %q", code, stderr, record, c.want)
			}
		})
	}
}
