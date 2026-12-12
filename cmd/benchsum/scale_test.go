package main

import (
	"bytes"
	"fmt"
	"math"
	"os"
	"path/filepath"
	"slices"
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
// by 5 s; nr_throttled at 5 before and after; and edit's changes, a file's
// new body by suffix.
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
		".attempt":           "2\n",
		".throttled_reruns":  "1\n",
		".cloud0":            "cpus: 0-7\nquota: 800000 100000\nnr_throttled: 5\n",
		".cloud1":            "cpus: 0-7\nquota: 800000 100000\nnr_throttled: 5\n",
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
	s, err := summarizeScale(p, p+".csv.gz", "s1m", "v1", 7)
	if err != nil {
		t.Fatal(err)
	}
	// Latencies 1 to 100 ms: the nearest-rank p90 is the 90th, p99 the 99th.
	if !s.Valid || s.Answers != 100 || s.P90 != 90 || s.P99 != 99 || s.Degraded != 0.02 || s.Round != 7 {
		t.Fatalf("%+v", s)
	}
	// nr_throttled 5 before and 5 after: read, and no rise.
	if s.Throttled == nil || *s.Throttled != 0 || s.throttled() {
		t.Fatalf("throttled %v", s.Throttled)
	}
	// 100 ticks over 100 recommendations: 10 ms each; the replica 1,000 ticks.
	if s.CPU["gateway"] != 10 || s.CPU["annshard-0"] != 50 || s.RSSReady["gateway"] != 204800*1024 || s.HWM["annshard-0"] != 2048*1024 || *s.ReadyS != 12.5 {
		t.Fatalf("CPU %v, RSS %v, HWM %v, ready %v", s.CPU, s.RSSReady, s.HWM, *s.ReadyS)
	}
	// The second attempt under the noise rule, after one run set aside for
	// throttling; without the script's records, neither is read.
	if s.Attempt == nil || *s.Attempt != 2 || s.Reruns == nil || *s.Reruns != 1 {
		t.Fatalf("attempt %v, reruns %v", s.Attempt, s.Reruns)
	}
	for _, suffix := range []string{".attempt", ".throttled_reruns"} {
		if err := os.Remove(p + suffix); err != nil {
			t.Fatal(err)
		}
	}
	if s, err = summarizeScale(p, p+".csv.gz", "s1m", "v1", 7); err != nil || s.Attempt != nil || s.Reruns != nil {
		t.Fatalf("without the records: attempt %v, reruns %v, %v", s.Attempt, s.Reruns, err)
	}
	if err := os.WriteFile(p+".attempt", []byte("two\n"), 0o644); err != nil {
		t.Fatal(err)
	}
	if _, err := summarizeScale(p, p+".csv.gz", "s1m", "v1", 7); err == nil {
		t.Error("an attempt that is no number gave no error")
	}
	if _, err := summarizeScale(p, p+".csv.gz", "s2m", "v1", 0); err == nil {
		t.Error("an unknown group gave no error")
	}
}

func TestScaleRunThrottled(t *testing.T) {
	dir := t.TempDir()
	cloud := func(n string) string { return "cpus: 0-7\nquota: 800000 100000\nnr_throttled: " + n + "\n" }
	for name, c := range map[string]struct {
		before, after string
		want          *float64 // nil: not read
		valid         bool
	}{
		"rose":           {cloud("5"), cloud("8"), p(3), true},
		"not read":       {cloud("missing"), cloud("missing"), nil, true},
		"not read after": {cloud("5"), cloud("missing"), nil, true},
		"fell":           {cloud("8"), cloud("5"), nil, true}, // not one cgroup's count: read as not read
	} {
		p := scaleFixture(t, dir, name, map[string]string{".cloud0": c.before, ".cloud1": c.after})
		s, err := summarizeScale(p, p+".csv.gz", "s26k-aa", "v1", 0)
		if err != nil {
			t.Fatal(err)
		}
		if s.Valid != c.valid || (s.Throttled == nil) != (c.want == nil) || c.want != nil && *s.Throttled != *c.want {
			t.Errorf("%s: valid %v, throttled %v, problems %v", name, s.Valid, s.Throttled, s.Problems)
		}
		if got, want := s.throttled(), c.want != nil && *c.want > 0; got != want {
			t.Errorf("%s: throttled() %v, want %v", name, got, want)
		}
	}
	// The JSON says a count not read is null, never 0.
	p := scaleFixture(t, dir, "null", map[string]string{".cloud0": cloud("missing")})
	s, err := summarizeScale(p, p+".csv.gz", "s1m", "v1", 0)
	if err != nil {
		t.Fatal(err)
	}
	if err := writeJSON(p+".summary.json", s); err != nil {
		t.Fatal(err)
	}
	if data, err := os.ReadFile(p + ".summary.json"); err != nil || !bytes.Contains(data, []byte(`"throttled_periods": null`)) {
		t.Errorf("summary lacks a null throttled_periods: %v\n%s", err, data)
	}
	for name, body := range map[string]string{"no line": "cpus: 0-7\nquota: max\n", "not a number": cloud("many"), "negative": cloud("-1")} {
		p := scaleFixture(t, dir, name, map[string]string{".cloud1": body})
		if _, err := summarizeScale(p, p+".csv.gz", "s1m", "v1", 0); err == nil {
			t.Errorf("%s: a cloud record without a count gave no error", name)
		}
	}
	p = scaleFixture(t, dir, "absent", nil)
	if err := os.Remove(p + ".cloud0"); err != nil {
		t.Fatal(err)
	}
	if _, err := summarizeScale(p, p+".csv.gz", "s1m", "v1", 0); err == nil {
		t.Error("a run without its cloud record gave no error")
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
		s, err := summarizeScale(p, p+".csv.gz", "s1m", "v1", 0)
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
		r := scaleRun{Name: fmt.Sprintf("%s-%g-%d", group, rate, i), Group: group, Rate: rate, Valid: true, Boot: "b", Commit: "c1",
			CPU: map[string]float64{"gateway": 1 + float64(i), "annshard-0": 1, "annshard-1": 1, "annshard-2": 1, "annshard-3": 1}}
		r.P90, r.P99, r.Degraded, r.Answers = p90s[i], p99s[i], degraded, 100
		out = append(out, r)
	}
	return out
}

// bolRuns are a group's ten runs of the bol.com check, round k's with p90
// p90s[k-1], a gateway CPU of gw[k-1] ms per recommendation and replicas'
// CPU of 4 times that.
func bolRuns(group string, p90s, gw []float64) []scaleRun {
	var out []scaleRun
	for i := range p90s {
		r := scaleRun{Name: fmt.Sprintf("%s-1000-%d", group, i+1), Group: group, Rate: 1000, Round: i + 1, Valid: true, Boot: "b", Commit: "c1", Throttled: p(0),
			CPU: map[string]float64{"gateway": gw[i], "annshard-0": gw[i], "annshard-1": gw[i], "annshard-2": gw[i], "annshard-3": gw[i]}}
		r.P90, r.P99, r.Answers = p90s[i], 2*p90s[i], 100
		out = append(out, r)
	}
	return out
}

// seq is n values from a in steps of d.
func seq(n int, a, d float64) []float64 {
	out := make([]float64, n)
	for i := range out {
		out[i] = a + float64(i)*d
	}
	return out
}

func TestBolVerdict(t *testing.T) {
	clean := func() []scaleRun {
		runs := bolRuns("s1m", seq(10, 41, 1), seq(10, 1, 0)) // p90 41 to 50 ms
		for i := range runs {
			runs[i].Degraded = 0.01
		}
		return runs
	}
	if v := bolVerdict(clean()); v != "pass" {
		t.Errorf("ten runs with p90 up to 50 ms and 1%% degraded: %s", v)
	}
	for name, c := range map[string]struct {
		edit func(rs []scaleRun) []scaleRun
		want string
	}{
		"p90":                   {func(rs []scaleRun) []scaleRun { rs[9].P90 = 50.01; return rs }, "fail"},
		"degraded":              {func(rs []scaleRun) []scaleRun { rs[0].Degraded = 0.0101; return rs }, "fail"},
		"invalid":               {func(rs []scaleRun) []scaleRun { rs[4].Valid = false; return rs }, "fail"},
		"count not read":        {func(rs []scaleRun) []scaleRun { rs[4].Throttled = nil; return rs }, "pass"},
		"flagged":               {func(rs []scaleRun) []scaleRun { rs[4].Noisy = true; return rs }, "not judged: 1 runs flagged or throttled"},
		"flagged and slow":      {func(rs []scaleRun) []scaleRun { rs[4].Noisy, rs[4].P90 = true, 80; return rs }, "not judged: 1 runs flagged or throttled"},
		"throttled and slow":    {func(rs []scaleRun) []scaleRun { rs[4].Throttled, rs[4].P90 = p(2), 80; return rs }, "not judged: 1 runs flagged or throttled"},
		"throttled, invalid":    {func(rs []scaleRun) []scaleRun { rs[4].Throttled, rs[4].Valid = p(2), false; return rs }, "not judged: 1 runs flagged or throttled"},
		"flagged, another slow": {func(rs []scaleRun) []scaleRun { rs[0].Noisy, rs[9].P90 = true, 80; return rs }, "fail"},
		"slow, another flagged": {func(rs []scaleRun) []scaleRun { rs[9].Noisy, rs[0].P90 = true, 80; return rs }, "fail"},
		"nine runs":             {func(rs []scaleRun) []scaleRun { return rs[:9] }, "not judged: 9 runs"},
		"nine runs, one slow":   {func(rs []scaleRun) []scaleRun { rs[0].P90 = 80; return rs[:9] }, "fail"},
		"nine, flagged slow":    {func(rs []scaleRun) []scaleRun { rs[0].Noisy, rs[0].P90 = true, 80; return rs[:9] }, "not judged: 9 runs"},
		"eleven runs":           {func(rs []scaleRun) []scaleRun { return append(rs, rs[0]) }, "not judged: 11 runs"},
		"a round twice":         {func(rs []scaleRun) []scaleRun { rs[9].Round = 9; return rs }, "not judged: no run of round 10"},
		"round 0":               {func(rs []scaleRun) []scaleRun { rs[0].Round = 0; return rs }, "not judged: no run of round 1"},
		"round 11":              {func(rs []scaleRun) []scaleRun { rs[9].Round = 11; return rs }, "not judged: no run of round 10"},
	} {
		if v := bolVerdict(c.edit(clean())); v != c.want {
			t.Errorf("%s: %q, want %q", name, v, c.want)
		}
	}
}

func TestPairRounds(t *testing.T) {
	// s1m's gateway CPU is twice s26k's in every round and its p90 three
	// times; the A/A group's are s26k's times 2, 1/4, 8, 1/16, ..., 1/1024,
	// each exact in binary.
	base := seq(10, 1, 0.1)
	var aa []float64
	for i, v := range base {
		aa = append(aa, v*math.Pow(2, float64(i+1)*[]float64{1, -1}[i%2]))
	}
	twice := func(vs []float64, k float64) []float64 {
		out := make([]float64, len(vs))
		for i, v := range vs {
			out[i] = k * v
		}
		return out
	}
	build := func() []scaleRun {
		return slices.Concat(bolRuns("s1m", twice(base, 3), twice(base, 2)), bolRuns("s26k", base, base), bolRuns("s26k-aa", aa, aa), bolRuns("vg", base, base))
	}
	near := func(got, want float64) bool { return math.Abs(got-want) < 1e-9 }

	got := pairRounds(build(), "s1m", "s26k")
	if len(got.Rounds) != 10 || got.Excluded != 0 || got.Noisy != 0 || len(got.Figures) != 4 {
		t.Fatalf("%+v", got)
	}
	// Every ratio is 2, 2 (four replicas each twice), 3 and 3: the interval
	// has no width and p is the least ten pairs give, 2/1024.
	for i, want := range []float64{2, 2, 3, 3} {
		f := got.Figures[i]
		if f.N != 10 || !near(f.Median, want) || !near(f.Lo, want) || !near(f.Hi, want) || f.P == nil || *f.P != 2.0/1024 {
			t.Errorf("%s: %+v, want ratio %v", pairFigures[i].name, f, want)
		}
	}
	// The A/A ratios' logarithms are as 1, -2, 3, ..., -10: the median is
	// between 1/4 and 2, the positive ranks sum to 25 of 55, 2.5 from the
	// mean, and all but the 39 + 40 + 40 + 39 assignments that sum to 26 to
	// 29 are as far: p = 866/1024 (scipy.stats.wilcoxon, method "exact", and
	// a count over the 1,024 assignments both give it).
	a := pairRounds(build(), "s26k-aa", "s26k").Figures[0]
	if a.N != 10 || !near(a.Median, 1.125) || a.Lo > 0.25 || a.Hi < 2 || a.P == nil || !near(*a.P, 866.0/1024) {
		t.Errorf("A/A: %+v, p %v", a, *a.P)
	}

	// Left out: round 3 (s1m invalid), round 5 (s26k throttled), round 6
	// (s1m more than 1% degraded), round 7 (no run of s26k). Round 2 is
	// flagged and stays; round 9's count was not read and stays; round 10
	// is 1% degraded and stays; round 4 lacks a replica's CPU in s1m, so
	// only the replicas' figure loses it.
	runs := build()
	runs[2].Valid = false
	runs[10+4].Throttled = p(1)
	runs[5].Degraded = 0.0101
	runs[9].Degraded = 0.01
	runs[1].Noisy = true
	runs[8].Throttled = nil
	delete(runs[3].CPU, "annshard-2")
	runs = slices.Delete(runs, 10+6, 10+7)
	got = pairRounds(runs, "s1m", "s26k")
	if !slices.Equal(got.Rounds, []int{1, 2, 4, 8, 9, 10}) || got.Excluded != 4 || got.Noisy != 1 {
		t.Fatalf("rounds %v, excluded %d, noisy %d", got.Rounds, got.Excluded, got.Noisy)
	}
	if n := []int{got.Figures[0].N, got.Figures[1].N, got.Figures[2].N, got.Figures[3].N}; !slices.Equal(n, []int{6, 5, 6, 6}) {
		t.Fatalf("figures' rounds %v, want 6, 5, 6, 6", n)
	}
	// Six pairs, all above 1: p is 2/64.
	if f := got.Figures[0]; !near(f.Median, 2) || *f.P != 2.0/64 {
		t.Errorf("%+v", f)
	}
	// The A/A pair loses rounds 5 and 7 only.
	if aa := pairRounds(runs, "s26k-aa", "s26k"); !slices.Equal(aa.Rounds, []int{1, 2, 3, 4, 6, 8, 9, 10}) || aa.Excluded != 2 || aa.Noisy != 0 {
		t.Errorf("A/A rounds %v, excluded %d, noisy %d", aa.Rounds, aa.Excluded, aa.Noisy)
	}
	// A grid run, round 0, is in no round.
	grid := scaleRuns("s1m", 1000, []float64{1}, []float64{1}, 0)
	if got := pairRounds(append(grid, bolRuns("s26k", base, base)...), "s1m", "s26k"); len(got.Rounds) != 0 || got.Excluded != 10 || got.Figures[0].N != 0 {
		t.Errorf("a grid run was compared: %+v", got)
	}
}

func TestConclude(t *testing.T) {
	names := []string{"pod-1", "pod-2", "pod-3"}
	iv := func(n int, lo, med, hi float64) paired { return paired{N: n, Median: med, Lo: lo, Hi: hi} }
	aa := []paired{iv(10, 0.95, 1, 1.05), iv(10, 0.9, 1, 1.1), iv(8, 0.97, 1, 1.02)}
	for name, c := range map[string]struct {
		names     []string
		ratio, aa []paired
		want      string
	}{
		"higher": {names, []paired{iv(10, 1.2, 1.3, 1.4), iv(10, 1.11, 1.2, 1.3), iv(8, 1.03, 1.1, 1.2)}, aa,
			"s1m is higher than s26k on all 3 machines: median ratios 1.300, 1.200, 1.100"},
		"lower": {names, []paired{iv(10, 0.7, 0.8, 0.94), iv(10, 0.7, 0.8, 0.89), iv(8, 0.7, 0.8, 0.96)}, aa,
			"s1m is lower than s26k on all 3 machines: median ratios 0.800, 0.800, 0.800"},
		// pod-2's interval starts at its A/A interval's end, not above it.
		"touches A/A": {names, []paired{iv(10, 1.2, 1.3, 1.4), iv(10, 1.1, 1.2, 1.3), iv(8, 1.03, 1.1, 1.2)}, aa,
			"no conclusion: on pod-2 the interval 1.100 to 1.300 is not on one side of 1 and of its A/A interval, 0.900 to 1.100"},
		// pod-3's interval ends below 1 but inside its A/A interval.
		"inside A/A below": {names, []paired{iv(10, 0.7, 0.8, 0.94), iv(10, 0.7, 0.8, 0.89), iv(8, 0.7, 0.8, 0.98)}, aa,
			"no conclusion: on pod-3 the interval 0.700 to 0.980 is not on one side of 1 and of its A/A interval, 0.970 to 1.020"},
		// Above its A/A interval, which lies below 1, but not above 1.
		"holds 1": {names, []paired{iv(10, 0.99, 1.3, 1.4), iv(10, 1.2, 1.3, 1.4), iv(8, 1.2, 1.3, 1.4)}, []paired{iv(10, 0.9, 0.95, 0.98), aa[1], aa[2]},
			"no conclusion: on pod-1 the interval 0.990 to 1.400 is not on one side of 1 and of its A/A interval, 0.900 to 0.980"},
		"directions": {names, []paired{iv(10, 1.2, 1.3, 1.4), iv(10, 0.7, 0.8, 0.89), iv(8, 1.2, 1.3, 1.4)}, aa,
			"no conclusion: s1m is higher on 2 machines and lower on 1"},
		"few rounds": {names, []paired{iv(10, 1.2, 1.3, 1.4), iv(7, 1.2, 1.3, 1.4), iv(8, 1.2, 1.3, 1.4)}, aa,
			"no conclusion: pod-2 compares 7 rounds and its A/A 10, fewer than 8"},
		"few A/A rounds": {names, []paired{iv(10, 1.2, 1.3, 1.4), iv(10, 1.2, 1.3, 1.4), iv(8, 1.2, 1.3, 1.4)}, []paired{aa[0], aa[1], iv(7, 0.97, 1, 1.02)},
			"no conclusion: pod-3 compares 8 rounds and its A/A 7, fewer than 8"},
		"two machines": {names[:2], []paired{iv(10, 1.2, 1.3, 1.4), iv(10, 1.2, 1.3, 1.4)}, aa[:2],
			"no conclusion: 2 machines, fewer than 3"},
	} {
		if got := conclude(c.names, c.ratio, c.aa); got != c.want {
			t.Errorf("%s:\n got %q\nwant %q", name, got, c.want)
		}
	}
}

// The replicas' sum is the same on every call. These four values add to 1
// in the order of the replicas' names and to 0 or 2 in other orders.
func TestReplicasCPUOrder(t *testing.T) {
	r := scaleRun{CPU: map[string]float64{"gateway": 3, "annshard-0": 1e16, "annshard-1": 1, "annshard-2": -1e16, "annshard-3": 1}}
	for i := range 200 {
		if got := replicasCPU(r); got == nil || *got != 1 {
			t.Fatalf("call %d: got %s, want 1", i, show(got, 1, "%g"))
		}
	}
	delete(r.CPU, "annshard-3")
	if got := replicasCPU(r); got != nil {
		t.Errorf("three replicas: got %g, want nil", *got)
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
	// The bol.com check: s1m's p90 40 to 49 ms and gateway CPU 2 ms, s26k's
	// p90 20 to 24.5 ms and gateway CPU 1 ms; the files' order is by name,
	// which puts round 10 before round 2.
	bol := slices.Concat(bolRuns("s1m", seq(10, 40, 1), seq(10, 2, 0)), bolRuns("s26k", seq(10, 20, 0.5), seq(10, 1, 0)))
	slices.SortStableFunc(bol, func(a, b scaleRun) int { return strings.Compare(a.Name, b.Name) })
	bol[0].Throttled = nil
	bol[2].Attempt, bol[2].Reruns = p(1), p(3)                                                // s1m-1000-2: its first attempt, after three runs set aside for throttling
	grid = append(grid, scaleRuns("s1m", 1000, []float64{1, 1, 1}, []float64{1, 1, 1}, 0)...) // a bisection rate: not in reading 3
	var b strings.Builder
	scaleTable(&b, grid, bol)
	out := b.String()
	for _, want := range []string{
		"| s1m | pass | 40.00 / 41.00 / 42.00 / 43.00 / 44.00 / 45.00 / 46.00 / 47.00 / 48.00 / 49.00 | 80.00 / 82.00 /",
		"- s1m: not decided, next rate 1100",
		"| 100 | s1m | 3 | 2.000 | 4.000 | 1.00 | 10.00 |", "| 100 | 1.00 | 1.00 | 1.00 | 2.00 |", "- s1m minus s26k: missing",
		// Medians of ten: p90 44.5 ms, p99 89 ms; the gateway 2 ms and four replicas of 2 ms.
		"| 1000 | s1m | 10 | 2.000 | 8.000 | 44.50 | 89.00 |",
		// Round 1 of s1m: its count was not read.
		"| s1m-1000-1 | s1m | 1000 | true | false | 0.00 | 40.00 | 80.00 | 0.00% | 2.000 | 8.000 | missing | missing | missing | missing | missing | missing | missing | missing |  |",
		"| s1m-1000-2 | s1m | 1000 | true | false | 0.00 | 41.00 | 82.00 | 0.00% | 2.000 | 8.000 | missing | missing | missing | missing | missing | 0 | 1 | 3 |  |",
		"## Reading 7: paired ratios at 1,000 requests/s",
		"| s1m over s26k | Gateway CPU | 10 | 2.000 | 2.000 to 2.000 | 0.0020 |",
		// p90's ratios run from 40/20 down to 49/24.5: each is 2.
		"| s1m over s26k | p90 | 10 | 2.000 | 2.000 to 2.000 | 0.0020 |",
		"s1m over s26k: 10 rounds compared, 0 left out (a run missing, invalid, throttled or more than 1% degraded), 0 compared with a flagged run.",
		"| s26k-aa over s26k | Gateway CPU | 0 | missing | missing | none |",
		"s26k-aa over s26k: 0 rounds compared, 10 left out",
	} {
		if !strings.Contains(out, want) {
			t.Errorf("table lacks %q:\n%s", want, out)
		}
	}
}
