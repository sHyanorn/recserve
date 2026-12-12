// Package scripts_test runs scripts/bench-scale.sh on a tree of stand-ins,
// as far as a step goes before it starts a process.
package scripts_test

import (
	"bytes"
	"errors"
	"os"
	"os/exec"
	"path/filepath"
	"runtime"
	"strings"
	"testing"
)

// scaleTree returns a root that holds the script, the shared record of
// versions and, under data, a manifest for each of its bundles: enough for
// gatebreak to reach its own checks.
func scaleTree(t *testing.T) (root string, env []string) {
	t.Helper()
	if runtime.GOOS != "linux" {
		t.Skip("the script reads /proc")
	}
	for _, tool := range []string{"bash", "taskset"} {
		if _, err := exec.LookPath(tool); err != nil {
			t.Skipf("%s is not installed", tool)
		}
	}
	root = t.TempDir()
	script, err := os.ReadFile("bench-scale.sh")
	if err != nil {
		t.Fatal(err)
	}
	write(t, filepath.Join(root, "scripts", "bench-scale.sh"), script)
	write(t, filepath.Join(root, "bench-results", "r1", "versions.txt"), []byte("s26k aaaa\ns1m bbbb\n"))
	data := filepath.Join(root, "data")
	for group, v := range map[string]string{"s26k": "aaaa", "s1m": "bbbb"} {
		write(t, filepath.Join(data, "synth", group, "bundle", v, "manifest.json"), []byte(`{"model_version": "`+v+`"}`+"\n"))
	}
	env = append(os.Environ(), "DATA="+data, "COMMIT=c0ffee", "RECSERVE_ORT_LIB=none", "MACHINE=",
		"GIT_CEILING_DIRECTORIES="+filepath.Dir(root))
	return root, env
}

func write(t *testing.T, path string, data []byte) {
	t.Helper()
	if err := os.MkdirAll(filepath.Dir(path), 0o755); err != nil {
		t.Fatal(err)
	}
	if err := os.WriteFile(path, data, 0o644); err != nil {
		t.Fatal(err)
	}
}

// gatebreak runs the step in root and returns its exit code and what it
// wrote to stderr.
func gatebreak(t *testing.T, root string, env []string) (code int, stderr string) {
	t.Helper()
	cmd := exec.Command("bash", filepath.Join(root, "scripts", "bench-scale.sh"), "gatebreak")
	cmd.Env = env
	var buf bytes.Buffer
	cmd.Stderr = &buf
	err := cmd.Run()
	var exit *exec.ExitError
	if err != nil && !errors.As(err, &exit) {
		t.Fatal(err)
	}
	return cmd.ProcessState.ExitCode(), buf.String()
}

// A broken variant that stopped is not built again: the step refuses while
// a group's record of the stop is in place, whatever commit it names, says
// how to go on, leaves the record as it is and starts nothing. The gate has
// passed for both groups here, so a step that went on would start the
// group's replicas, log it and write under raw.
func TestGatebreakStoppedIsNotRunAgain(t *testing.T) {
	for _, tc := range []struct{ name, group, commit string }{
		{"this commit", "s26k", "c0ffee"},
		{"another commit", "s26k", "decaf"},
		{"the first group", "s1m", "c0ffee"},
	} {
		t.Run(tc.name, func(t *testing.T) {
			root, env := scaleTree(t)
			gate := filepath.Join(root, "bench-results", "r1", "gate")
			record := filepath.Join(gate, tc.group+"-break.stopped.txt")
			want := []byte("build 1\nPASS\nbuild 2\nPASS\nbuild 3\nPASS\nstopped: three builds gave the gateway's answers\ncommit: " + tc.commit + "\n")
			write(t, record, want)
			for _, g := range []string{"s1m", "s26k"} {
				write(t, filepath.Join(gate, g+".txt"), []byte("--- PASS: TestScaleGate (1.00s)\nPASS\ncommit: c0ffee\n"))
			}
			code, stderr := gatebreak(t, root, env)
			if code != 1 {
				t.Errorf("exit %d, want 1", code)
			}
			if strings.Count(stderr, "\n") != 1 {
				t.Errorf("stderr %q, want the refusal's one line and nothing after it", stderr)
			}
			for _, part := range []string{tc.group + "-break.stopped.txt", "commit: " + tc.commit, "not built again", filepath.Join("gate", "set-aside") + "/", "docs/DECISIONS.md"} {
				if !strings.Contains(stderr, part) {
					t.Errorf("stderr %q does not hold %q", stderr, part)
				}
			}
			if got, err := os.ReadFile(record); err != nil || !bytes.Equal(got, want) {
				t.Errorf("the record is now %q (%v)", got, err)
			}
			left, err := filepath.Glob(filepath.Join(gate, "*-break.txt*"))
			if err != nil || len(left) != 0 {
				t.Errorf("the step wrote %v (%v)", left, err)
			}
			if logs, err := os.ReadDir(filepath.Join(gate, "raw")); err != nil || len(logs) != 0 {
				t.Errorf("the step started processes: raw holds %v (%v)", logs, err)
			}
		})
	}
}

// Without a record of a stop the step goes on to its own checks: here the
// gate has not passed.
func TestGatebreakWithoutStop(t *testing.T) {
	root, env := scaleTree(t)
	code, stderr := gatebreak(t, root, env)
	if code != 1 || !strings.Contains(stderr, "the gate has not passed for s1m on c0ffee") {
		t.Errorf("exit %d, stderr %q, want exit 1 for the gate", code, stderr)
	}
}
