diff cmd/benchsum/scale_test.go.orig cmd/benchsum/scale_test.go
--- cmd/benchsum/scale_test.go.orig
+++ cmd/benchsum/scale_test.go
@@ -119,7 +119,7 @@
 		"missing":  {map[string]string{".at1.proc": "clk_tck 100\n"}, "process annshard-0 missing or replaced"},
 		"never read": {map[string]string{".ready.proc": strings.ReplaceAll(procFixture(4242, 0, 0), "annshard-3 80", "x 80"),
 			".at0.proc": strings.ReplaceAll(procFixture(4242, 100, 100), "annshard-3 80", "x 80"), ".at1.proc": strings.ReplaceAll(procFixture(4242, 150, 150), "annshard-3 80", "x 80")}, "process annshard-3 missing or replaced"},
-		"version":  {map[string]string{".json": `{"target_rate":1000,"valid":true,"versions":{"v1":90,"v2":10}}`}, "versions answered"},
+		"version": {map[string]string{".json": `{"target_rate":1000,"valid":true,"versions":{"v1":90,"v2":10}}`}, "versions answered"},
 	} {
 		p := scaleFixture(t, dir, name, c.edit)
 		s, err := summarizeScale(p, p+".csv.gz", "s1m", "v1")
package main

import (
	"fmt"
	"os"
	"path/filepath"
	"strings"
	"testing"
)

// procFixture is a /proc snapshot of a gateway whose command name holds
// spaces and parentheses, utime u and stime s ticks at 100 a second, and of
// one replica.
func procFixture(gwPID, u, s int) string {
	stat := func(pid int, comm string, utime, stime int) string {
		return fmt.Sprintf("%d (%s) S 1 %d %d 0 -1 4194560 120 0 0 0 %d %d 0 0 20 0 9 0 5000 1000000 300 18446744073709551615", pid, comm, pid, pid, utime, stime)
	}
	return "clk_tck 100\n" +
		fmt.Sprintf("gateway %d stat %s\n", gwPID, stat(gwPID, "gate way) (x", u, s)) +
		fmt.Sprintf("gateway %d VmRSS:\t  204800 kB\ngateway %d VmHWM:\t  409600 kB\n", gwPID, gwPID) +
		fmt.Sprintf("annshard-0 77 stat %s\nannshard-0 77 VmRSS:\t 1024 kB\nannshard-0 77 VmHWM:\t 2048 kB\n", stat(77, "annshard", 10*u, 0)) +
		fmt.Sprintf("annshard-1 78 stat %s\nannshard-2 79 stat %s\nannshard-3 80 stat %s\n", stat(78, "annshard", 0, 0), stat(79, "annshard", 0, 0), stat(80, "annshard", 0, 0))
}

func TestParseProc(t *testing.T) {
	path := filepath.Join(t.TempDir(), "x.proc")
	if err := os.WriteFile(path, []byte(procFixture(4242, 250, 150)), 0o644); err != nil {
		t.Fatal(err)
	}
	got, err := parseProc(path)
	if err != nil {
		t.Fatal(err)
	}
	gw := got["gateway"]
	// 400 ticks at 100 a second is 4 s.
	if gw.PID != 4242 || gw.CPU != 4e9 || *gw.RSS != 204800*1024 || *gw.HWM != 409600*1024 {
		t.Fatalf("gateway %+v, RSS %v, HWM %v", gw, *gw.RSS, *gw.HWM)
	}
	if r := got["annshard-0"]; r.CPU != 25e9 || *r.HWM != 2048*1024 {
		t.Fatalf("annshard-0 %+v", r)
	}
	for _, bad := range []string{"gateway 1 stat 1 (x S 1\n", "clk_tck 100\ngateway 1 stat 1 (x) S 1 2 3\n", "gateway 1 VmRSS: 12 MB\n", "clk_tck 100\ngateway 1 stat 1 (x) S" + strings.Repeat(" 1", 16) + "\n", "gateway 1 stat 1 (x) S" + strings.Repeat(" 1", 20) + "\n"} {
		if err := os.WriteFile(path, []byte(bad), 0o644); err != nil {
			t.Fatal(err)
		}
		if _, err := parseProc(path); err == nil {
			t.Errorf("parseProc(%q) gave no error", bad)
		}
	}
}

// scaleFixture writes a run of the scale stage: 100 recommendations in its
// window, the k-th due at k ms with a latency of k + 1 ms, the last 2
// degraded; the gateway's CPU rising by 1 s (100 ticks) and the replica's
// by 5 s; and edit's changes, a file's new body by suffix.
func scaleFixture(t *testing.T, dir, name string, edit map[string]string) string {
	t.Helper()
	prefix := filepath.Join(dir, name)
	files := map[string]string{
		".json":              `{"target_rate":1000,"achieved_rate":1000,"warmup_s":0,"duration_s":1,"valid":true,"versions":{"v1":100}}`,
		".noise-before.json": `{"noisy": false}`,
		".noise-after.json":  `{"noisy": false}`,
		".boot":              "b00t\n",
		".commit":            "c0ffee\n",
		".ready.proc":        procFixture(4242, 0, 0),
		".at0.proc":          procFixture(4242, 100, 100),
		".at1.proc":          procFixture(4242, 150, 150),
		".ready_s":           "12.5\n",
	}
	for k, v := range edit {
		files[k] = v
	}
	for suffix, body := range files {
		if err := os.WriteFile(prefix+suffix, []byte(body), 0o644); err != nil {
			t.Fatal(err)
		}
	}
	var b strings.Builder
	b.WriteString("i,path,due_ms,latency_ms,status,outcome,degraded,answered,shards\n")
	for i := range 100 {
		deg := ""
		if i >= 98 {
			deg = "ranker_timeout"
		}
		fmt.Fprintf(&b, "%d,/v1/recommend,%d,%d,200,recommend_ok,%s,2,2\n", i, i, i+1, deg)
	}
	if err := writeGz(prefix+".csv.gz", b.String()); err != nil {
		t.Fatal(err)
	}
	return prefix
}

func TestScaleRun(t *testing.T) {
	p := scaleFixture(t, t.TempDir(), "s1m-1000-1", nil)
	s, err := summarizeScale(p, p+".csv.gz", "s1m", "v1")
	if err != nil {
		t.Fatal(err)
	}
	// Latencies 1 to 100 ms: the nearest-rank p90 is the 90th, p99 the 99th.
	if !s.Valid || s.Answers != 100 || s.P90 != 90 || s.P99 != 99 || s.Degraded != 0.02 {
		t.Fatalf("%+v", s)
	}
	// 100 ticks over 100 recommendations: 10 ms each; the replica 1,000 ticks.
	if s.CPU["gateway"] != 10 || s.CPU["annshard-0"] != 50 || s.RSSReady["gateway"] != 204800*1024 || s.HWM["annshard-0"] != 2048*1024 || *s.ReadyS != 12.5 {
		t.Fatalf("CPU %v, RSS %v, HWM %v, ready %v", s.CPU, s.RSSReady, s.HWM, *s.ReadyS)
	}
	if _, err := summarizeScale(p, p+".csv.gz", "s2m", "v1"); err == nil {
		t.Error("an unknown group gave no error")
	}
}

func TestScaleRunChecks(t *testing.T) {
	dir := t.TempDir()
	for name, c := range map[string]struct {
		edit map[string]string
		want string
	}{
		"replaced": {map[string]string{".at1.proc": procFixture(4343, 150, 150)}, "process gateway missing or replaced"},
		"missing":  {map[string]string{".at1.proc": "clk_tck 100\n"}, "process annshard-0 missing or replaced"},
		"never read": {map[string]string{".ready.proc": strings.ReplaceAll(procFixture(4242, 0, 0), "annshard-3 80", "x 80"),
			".at0.proc": strings.ReplaceAll(procFixture(4242, 100, 100), "annshard-3 80", "x 80"), ".at1.proc": strings.ReplaceAll(procFixture(4242, 150, 150), "annshard-3 80", "x 80")}, "process annshard-3 missing or replaced"},
		"version": {map[string]string{".json": `{"target_rate":1000,"valid":true,"versions":{"v1":90,"v2":10}}`}, "versions answered"},
	} {
		p := scaleFixture(t, dir, name, c.edit)
		s, err := summarizeScale(p, p+".csv.gz", "s1m", "v1")
		if err != nil {
			t.Fatal(err)
		}
		if s.Valid || !strings.Contains(strings.Join(s.Problems, "; "), c.want) {
			t.Errorf("%s: valid %v, problems %v, want %q", name, s.Valid, s.Problems, c.want)
		}
	}
}

func scaleRuns(group string, rate float64, p90s, p99s []float64, degraded float64) []scaleRun {
	var out []scaleRun
	for i := range p90s {
		r := scaleRun{Name: fmt.Sprintf("%s-%g-%d", group, rate, i), Group: group, Rate: rate, Valid: true, Boot: "b",
			CPU: map[string]float64{"gateway": 1 + float64(i), "annshard-0": 1, "annshard-1": 1, "annshard-2": 1, "annshard-3": 1}}
		r.P90, r.P99, r.Degraded, r.Answers = p90s[i], p99s[i], degraded, 100
		out = append(out, r)
	}
	return out
}

func TestBolPass(t *testing.T) {
	if !bolPass(scaleRuns("s1m", 1000, []float64{40, 50, 30}, []float64{90, 90, 90}, 0.01)) {
		t.Error("p90 up to 50 ms and 1% degraded should pass, whatever p99")
	}
	for name, runs := range map[string][]scaleRun{
		"p90":      scaleRuns("s1m", 1000, []float64{40, 50.01, 30}, []float64{1, 1, 1}, 0),
		"degraded": scaleRuns("s1m", 1000, []float64{1, 1, 1}, []float64{1, 1, 1}, 0.0101),
		"two runs": scaleRuns("s1m", 1000, []float64{1, 1}, []float64{1, 1}, 0),
	} {
		if bolPass(runs) {
			t.Errorf("%s: passes", name)
		}
	}
}

func TestScaleNextAndTable(t *testing.T) {
	var grid []scaleRun
	for _, rate := range []float64{100, 200, 400, 800} {
		grid = append(grid, scaleRuns("s1m", rate, []float64{1, 1, 1}, []float64{10, 10, 10}, 0)...)
		grid = append(grid, scaleRuns("s26k", rate, []float64{1, 1, 1}, []float64{5, 5, 5}, 0)...)
	}
	grid = append(grid, scaleRuns("s1m", 1200, []float64{1, 1, 1}, []float64{200, 200, 200}, 0)...)
	next, done, _, err := scaleNext(grid, "s1m", "b")
	if err != nil || done || next != 1000 {
		t.Fatalf("s1m: next %g, done %v, %v; want the bisection's 1000", next, done, err)
	}
	if next, _, _, err := scaleNext(grid, "s26k", "b"); err != nil || next != 1200 {
		t.Fatalf("s26k: next %g, want 1200", next)
	}
	grid[0].Boot = "other"
	if _, _, _, err := scaleNext(grid, "s1m", "b"); err == nil {
		t.Fatal("a run of another boot gave no error")
	}
	grid[0].Boot = "b"
	bol := scaleRuns("s1m", 1000, []float64{40, 41, 42}, []float64{60, 61, 62}, 0)
	grid = append(grid, scaleRuns("s1m", 1000, []float64{1, 1, 1}, []float64{1, 1, 1}, 0)...) // a bisection rate: not in reading 3
	var b strings.Builder
	scaleTable(&b, grid, bol)
	out := b.String()
	for _, want := range []string{"| s1m | pass | 40.00 / 41.00 / 42.00 | 60.00 / 61.00 / 62.00 |", "- s1m: not decided, next rate 1100",
		"| 100 | s1m | 3 | 2.000 | 4.000 | 1.00 | 10.00 |", "| 100 | 1.00 | 1.00 | 1.00 | 2.00 |", "- s1m minus s26k: missing", "| 1000 | s1m | 3 | 2.000 | 4.000 | 41.00 | 61.00 |"} {
		if !strings.Contains(out, want) {
			t.Errorf("table lacks %q:\n%s", want, out)
		}
	}
}
