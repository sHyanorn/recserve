package scripts_test

import (
	"os"
	"os/exec"
	"path/filepath"
	"slices"
	"strings"
	"testing"
)

// fresh, of bench-lib.sh, recreates Kafka before it recreates the
// services, so that a gateway, which reads the events topic's records of
// its window before its start (D062), finds none of an earlier run's.
// docker is a stand-in that records its arguments.
func TestFreshRecreatesKafka(t *testing.T) {
	if _, err := exec.LookPath("bash"); err != nil {
		t.Skip("bash is not installed")
	}
	dir := t.TempDir()
	calls := filepath.Join(dir, "calls")
	lib, err := filepath.Abs("bench-lib.sh")
	if err != nil {
		t.Fatal(err)
	}
	cmd := exec.Command("bash", "-c", `source "$LIB"
docker() { echo "$*" >>"$CALLS"; }
ip_of() { echo 192.0.2.1; }
curl() { :; }
fresh`)
	cmd.Dir = dir
	cmd.Env = append(os.Environ(), "LIB="+lib, "CALLS="+calls, "OUT="+dir, "REF=1")
	if out, err := cmd.CombinedOutput(); err != nil {
		t.Fatalf("fresh: %v %s", err, out)
	}
	b, err := os.ReadFile(calls)
	if err != nil {
		t.Fatal(err)
	}
	lines := strings.Split(strings.TrimSpace(string(b)), "\n")
	kafka := slices.IndexFunc(lines, func(l string) bool {
		f := strings.Fields(l)
		return slices.Contains(f, "--force-recreate") && slices.Contains(f, "kafka")
	})
	gateway := slices.IndexFunc(lines, func(l string) bool {
		f := strings.Fields(l)
		return slices.Contains(f, "--force-recreate") && slices.Contains(f, "gateway")
	})
	if kafka < 0 || gateway < 0 || kafka > gateway {
		t.Fatalf("fresh ran:\n%s\nwant Kafka recreated before the gateway", b)
	}
}
