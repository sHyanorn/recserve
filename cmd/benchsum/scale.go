package main

import (
	"cmp"
	"fmt"
	"maps"
	"math"
	"os"
	"path/filepath"
	"slices"
	"strconv"
	"strings"
)

// The scale stage (docs/BENCHMARK_PROTOCOL.md, Scale (G19 R1, D073), and its
// amendment of 2026-12-12 for rented machines, D074): the gateway and the
// replicas run as processes, read from /proc. A reading that could not be
// taken is missing, never 0.

// scaleGroups are the groups of the scale stage, in table order: the
// 1M-item and 25,612-item synthetic catalogues, the latter a second time
// (the A/A control of the bol.com check), Video_Games (the real control)
// and the 1M-item catalogue searched exactly.
var scaleGroups = []string{"s1m", "s26k", "s26k-aa", "vg", "s1m-exact"}

// costRates are the rates of reading 3: the grid's first four and the
// bol.com check's.
var costRates = []float64{100, 200, 400, 800, 1000}

// procReading is one process in a /proc snapshot.
type procReading struct {
	PID   int
	Start float64  // starttime, in ticks since boot: with PID, which process it is
	CPU   float64  // utime plus stime, in ns
	RSS   *float64 // VmRSS, bytes
	HWM   *float64 // VmHWM, bytes
}

// parseProc reads a snapshot written by scripts/bench-scale.sh: a line
// "clk_tck <ticks per second>", then per process "<name> <pid> stat
// <the content of /proc/<pid>/stat>" and "<name> <pid> VmRSS: <n> kB" and
// "... VmHWM: <n> kB" from /proc/<pid>/status. A process whose stat line is
// missing is not in the result.
func parseProc(path string) (map[string]procReading, error) {
	data, err := os.ReadFile(path)
	if err != nil {
		return nil, err
	}
	tick := 0.0
	out := map[string]procReading{}
	status := map[string][2]*float64{}
	for line := range strings.Lines(string(data)) {
		f := strings.Fields(line)
		if len(f) == 0 {
			continue
		}
		if f[0] == "clk_tck" && len(f) == 2 {
			if tick, err = strconv.ParseFloat(f[1], 64); err != nil || tick <= 0 {
				return nil, fmt.Errorf("%s: clk_tck %q", path, f[1])
			}
			continue
		}
		if len(f) < 4 {
			return nil, fmt.Errorf("%s: line %q", path, strings.TrimSpace(line))
		}
		name := f[0]
		pid, err := strconv.Atoi(f[1])
		if err != nil {
			return nil, fmt.Errorf("%s: pid in %q", path, strings.TrimSpace(line))
		}
		switch f[2] {
		case "stat":
			// The command name is in parentheses and may hold spaces and
			// parentheses itself; the fields after it start at the last ')'.
			stat := strings.SplitN(strings.TrimSpace(line), " stat ", 2)[1]
			end := strings.LastIndexByte(stat, ')')
			if end < 0 {
				return nil, fmt.Errorf("%s: stat of %s has no command name", path, name)
			}
			rest := strings.Fields(stat[end+1:])
			// rest[0] is field 3 (state), so field n is rest[n-3]: utime is
			// field 14, stime field 15 and starttime field 22 (proc(5)).
			if len(rest) < 20 {
				return nil, fmt.Errorf("%s: stat of %s has %d fields after the command name", path, name, len(rest))
			}
			utime, err1 := strconv.ParseFloat(rest[11], 64)
			stime, err2 := strconv.ParseFloat(rest[12], 64)
			start, err3 := strconv.ParseFloat(rest[19], 64)
			if err1 != nil || err2 != nil || err3 != nil {
				return nil, fmt.Errorf("%s: utime, stime or starttime of %s", path, name)
			}
			out[name] = procReading{PID: pid, Start: start, CPU: utime + stime}
		case "VmRSS:", "VmHWM:":
			if len(f) != 5 || f[4] != "kB" {
				return nil, fmt.Errorf("%s: line %q", path, strings.TrimSpace(line))
			}
			kb, err := strconv.ParseFloat(f[3], 64)
			if err != nil {
				return nil, fmt.Errorf("%s: %w", path, err)
			}
			b := kb * 1024
			s := status[name]
			s[map[string]int{"VmRSS:": 0, "VmHWM:": 1}[f[2]]] = &b
			status[name] = s
		default:
			return nil, fmt.Errorf("%s: line %q", path, strings.TrimSpace(line))
		}
	}
	if tick == 0 && len(out) > 0 {
		return nil, fmt.Errorf("%s: no clk_tck line", path)
	}
	for name, r := range out {
		r.CPU *= 1e9 / tick
		r.RSS, r.HWM = status[name][0], status[name][1]
		out[name] = r
	}
	return out, nil
}

// scaleRun is one run of the scale stage.
type scaleRun struct {
	Name     string   `json:"name"`
	Group    string   `json:"group"`
	Version  string   `json:"version"` // the bundle the group serves
	Boot     string   `json:"boot"`
	Commit   string   `json:"commit"`
	Rate     float64  `json:"rate"`
	Valid    bool     `json:"valid"`
	Problems []string `json:"problems,omitempty"`
	Noisy    bool     `json:"noisy"`
	Achieved float64  `json:"achieved_rate"`
	stats
	// Per process: CPU time over the window per recommendation answered,
	// in ms; resident memory just before loadgen starts and once it has
	// stopped, and the peak then, in bytes.
	CPU      map[string]float64 `json:"cpu_ms_per_recommendation"`
	RSSReady map[string]float64 `json:"rss_ready"`
	RSSEnd   map[string]float64 `json:"rss_end"`
	HWM      map[string]float64 `json:"vm_hwm"`
	ReadyS   *float64           `json:"gateway_ready_s"` // from the gateway's start to its first /readyz 200
	// Round is the run's round of the bol.com check, 0 for any other run.
	Round int `json:"round,omitempty"`
	// Throttled is the rise of the cgroup's nr_throttled over the run, nil
	// if it could not be read or fell.
	Throttled *float64 `json:"throttled_periods"`
	// Attempt is the run's attempt under the noise rule, from 1, and Reruns
	// the times it ran again before this for throttling; nil if the script
	// did not record them.
	Attempt *float64 `json:"attempt"`
	Reruns  *float64 `json:"throttled_reruns"`
}

// throttled reports whether the cgroup is known to have reached its CPU
// quota during the run.
func (r scaleRun) throttled() bool { return r.Throttled != nil && *r.Throttled > 0 }

// readThrottled reads nr_throttled from a cloud record of
// scripts/bench-scale.sh, its line "nr_throttled: <n>", nil if the script
// could not read it ("missing").
func readThrottled(path string) (*float64, error) {
	data, err := os.ReadFile(path)
	if err != nil {
		return nil, err
	}
	for line := range strings.Lines(string(data)) {
		v, ok := strings.CutPrefix(strings.TrimSpace(line), "nr_throttled: ")
		if !ok {
			continue
		}
		if v == "missing" {
			return nil, nil
		}
		n, err := strconv.ParseFloat(v, 64)
		if err != nil || n < 0 {
			return nil, fmt.Errorf("%s: nr_throttled %q", path, v)
		}
		return &n, nil
	}
	return nil, fmt.Errorf("%s: no nr_throttled line", path)
}

// summarizeScale reads a run of group serving version: PREFIX.json, the
// loadgen report; raw, its samples; PREFIX.noise-before.json and
// -after.json; PREFIX.boot and .commit; PREFIX.ready.proc, .at0.proc and
// .at1.proc, the processes' /proc snapshots just before loadgen starts,
// when the window starts and once loadgen has stopped (parseProc);
// PREFIX.ready_s, if the gateway's time to ready was taken; PREFIX.attempt
// and .throttled_reruns, if the script recorded them; and PREFIX.cloud0 and
// .cloud1, the cloud records before and after the run (readThrottled).
// round is its round of the bol.com check, 0 for any other run. The run is
// invalid if loadgen's checks fail, a recommendation names another version,
// or a process is missing at either end of the window or was replaced in
// it. A count of nr_throttled lower after the run than before it is not one
// cgroup's, and is read as not read.
func summarizeScale(prefix, raw, group, version string, round int) (scaleRun, error) {
	if !slices.Contains(scaleGroups, group) {
		return scaleRun{}, fmt.Errorf("group %q, want one of %v", group, scaleGroups)
	}
	var r struct {
		loadReport
		Versions map[string]int `json:"versions"`
	}
	if err := readJSON(prefix+".json", &r); err != nil {
		return scaleRun{}, err
	}
	samples, err := readSamples(raw)
	if err != nil {
		return scaleRun{}, err
	}
	s := scaleRun{Name: filepath.Base(prefix), Group: group, Version: version, Round: round, Rate: r.Target, Valid: r.Valid,
		Problems: r.Problems, Achieved: r.Achieved, stats: describe(samples, r.Warmup*1000, math.Inf(1)),
		CPU: map[string]float64{}, RSSReady: map[string]float64{}, RSSEnd: map[string]float64{}, HWM: map[string]float64{}}
	problem := func(format string, a ...any) {
		s.Valid = false
		s.Problems = append(s.Problems, fmt.Sprintf(format, a...))
	}
	if s.Noisy, err = noisy(prefix); err != nil {
		return scaleRun{}, err
	}
	for _, f := range []struct {
		suffix string
		v      *string
	}{{".boot", &s.Boot}, {".commit", &s.Commit}} {
		data, err := os.ReadFile(prefix + f.suffix)
		if err != nil {
			return scaleRun{}, err
		}
		*f.v = strings.TrimSpace(string(data))
	}
	if len(r.Versions) != 1 || r.Versions[version] == 0 {
		problem("versions answered %v, want %s only", r.Versions, version)
	}
	ready, err := parseProc(prefix + ".ready.proc")
	if err != nil {
		return scaleRun{}, err
	}
	p0, err := parseProc(prefix + ".at0.proc")
	if err != nil {
		return scaleRun{}, err
	}
	p1, err := parseProc(prefix + ".at1.proc")
	if err != nil {
		return scaleRun{}, err
	}
	// The gateway and the four replicas must be read in every snapshot.
	names := map[string]bool{"gateway": true, "annshard-0": true, "annshard-1": true, "annshard-2": true, "annshard-3": true}
	for _, m := range []map[string]procReading{ready, p0, p1} {
		for n := range m {
			names[n] = true
		}
	}
	for _, n := range slices.Sorted(maps.Keys(names)) {
		a, ok0 := p0[n]
		b, ok1 := p1[n]
		x, okR := ready[n]
		if !ok0 || !ok1 || !okR || a.PID != b.PID || a.Start != b.Start || x.PID != a.PID || x.Start != a.Start {
			problem("process %s missing or replaced over the window", n)
			continue
		}
		if s.Answers > 0 {
			s.CPU[n] = (b.CPU - a.CPU) / 1e6 / float64(s.Answers)
		}
		if x.RSS != nil {
			s.RSSReady[n] = *x.RSS
		}
		if b.RSS != nil {
			s.RSSEnd[n] = *b.RSS
		}
		if b.HWM != nil {
			s.HWM[n] = *b.HWM
		}
	}
	for _, f := range []struct {
		suffix string
		v      **float64
	}{{".ready_s", &s.ReadyS}, {".attempt", &s.Attempt}, {".throttled_reruns", &s.Reruns}} {
		data, err := optional(prefix + f.suffix)
		if err != nil {
			return scaleRun{}, err
		}
		if data == nil {
			continue
		}
		v, err := strconv.ParseFloat(strings.TrimSpace(string(data)), 64)
		if err != nil {
			return scaleRun{}, fmt.Errorf("%s%s: %w", prefix, f.suffix, err)
		}
		*f.v = &v
	}
	t0, err := readThrottled(prefix + ".cloud0")
	if err != nil {
		return scaleRun{}, err
	}
	t1, err := readThrottled(prefix + ".cloud1")
	if err != nil {
		return scaleRun{}, err
	}
	if t0 != nil && t1 != nil && *t1 >= *t0 {
		s.Throttled = p(*t1 - *t0)
	}
	return s, nil
}

func readScaleRuns(dir string) ([]scaleRun, error) {
	paths, err := filepath.Glob(filepath.Join(dir, "*.summary.json"))
	if err != nil {
		return nil, err
	}
	runs := make([]scaleRun, 0, len(paths))
	for _, p := range paths {
		var r scaleRun
		if err := readJSON(p, &r); err != nil {
			return nil, err
		}
		runs = append(runs, r)
	}
	slices.SortStableFunc(runs, func(a, b scaleRun) int { return cmp.Compare(a.Name, b.Name) })
	return runs, nil
}

func (r scaleRun) summary() runSummary {
	return runSummary{Name: r.Name, Rate: r.Rate, Valid: r.Valid, Noisy: r.Noisy, stats: r.stats}
}

// scaleNext returns a group's next rate in the grid and bisection of Load
// tests (nextRate) to 4,000 requests/s, as Stream state at production cost
// takes them, from its runs on boot, or done with its headline.
func scaleNext(runs []scaleRun, group, boot string) (next float64, done bool, headline float64, err error) {
	byRate := map[float64][]runSummary{}
	for _, r := range runs {
		if r.Group != group {
			continue
		}
		if r.Boot != boot {
			return 0, false, 0, fmt.Errorf("%s ran on boot %s, not %s", r.Name, r.Boot, boot)
		}
		byRate[r.Rate] = append(byRate[r.Rate], r.summary())
	}
	verdicts := map[float64]rateVerdict{}
	for rate, rs := range byRate {
		if len(rs) >= 3 {
			meets, stop, _ := verdict(rs)
			verdicts[rate] = rateVerdict{meets, stop}
		}
	}
	next, done, headline = nextRate(verdicts, true, 4000)
	return next, done, headline, nil
}

// bolVerdict is the bol.com check of a group's runs at 1,000 requests/s on
// one machine. It fails if a run that is unflagged and not throttled is
// invalid or misses a bound, p90 ≤ 50 ms and at most 1% of its
// recommendations degraded: the machine gives no excuse for it, however
// many runs there are. It passes if its runs are rounds 1 to bolRounds, one
// each, and each is valid, unflagged, not throttled and within the bounds.
// Otherwise it is not judged, and the verdict says why: a flagged or
// throttled run neither passes nor fails the group. A run whose
// nr_throttled could not be read counts as not throttled.
func bolVerdict(runs []scaleRun) string {
	excused := 0
	rounds := map[int]bool{}
	for _, r := range runs {
		rounds[r.Round] = true
		switch {
		case r.Noisy || r.throttled():
			excused++
		case !r.Valid || r.P90 > 50 || r.Degraded > 0.01:
			return "fail"
		}
	}
	if len(runs) != bolRounds {
		return fmt.Sprintf("not judged: %d runs", len(runs))
	}
	for round := 1; round <= bolRounds; round++ {
		if !rounds[round] {
			return fmt.Sprintf("not judged: no run of round %d", round)
		}
	}
	if excused > 0 {
		return fmt.Sprintf("not judged: %d runs flagged or throttled", excused)
	}
	return "pass"
}

// ofGroup returns the runs of group g, a bol.com check's in round order.
func ofGroup(runs []scaleRun, g string) []scaleRun {
	var out []scaleRun
	for _, r := range runs {
		if r.Group == g {
			out = append(out, r)
		}
	}
	slices.SortStableFunc(out, func(a, b scaleRun) int { return cmp.Compare(a.Round, b.Round) })
	return out
}

// headline describes a group's headline from the grid's runs: its value, or
// nil with why there is none; capped if it is 4,000 or more.
func headline(grid []scaleRun, g string) (h *float64, capped bool, text string) {
	runs := ofGroup(grid, g)
	if len(runs) == 0 {
		return nil, false, "no runs"
	}
	next, done, v, err := scaleNext(runs, g, runs[0].Boot)
	switch {
	case err != nil:
		return nil, false, err.Error()
	case !done:
		return nil, false, fmt.Sprintf("not decided, next rate %g", next)
	case v == 0:
		return nil, false, "no headline"
	case v >= 4000:
		return p(v), true, "4000 requests/s or more"
	}
	return p(v), false, fmt.Sprintf("%g requests/s", v)
}

// pairFigures are the figures of a run that reading 7 compares, in table
// order; a figure that could not be taken is nil.
var pairFigures = []struct {
	name string
	of   func(scaleRun) *float64
}{
	{"Gateway CPU", func(r scaleRun) *float64 { return entry(r.CPU, "gateway") }},
	{"Replicas CPU", replicasCPU},
	{"p90", func(r scaleRun) *float64 { return p(r.P90) }},
	{"p99", func(r scaleRun) *float64 { return p(r.P99) }},
}

// scalePairs are the pairs of groups of reading 7: the comparison, and the
// A/A control that gives the machine's own spread.
var scalePairs = [][2]string{{"s1m", "s26k"}, {"s26k-aa", "s26k"}}

// pairedReading is reading 7 for one pair of groups on one machine.
type pairedReading struct {
	Rounds   []int    // the rounds compared
	Excluded int      // rounds of the check left out
	Noisy    int      // rounds compared in which a run is flagged
	Figures  []paired // as pairFigures; N 0 where no round has the figure in both runs
}

// pairRounds compares groups a and b over the rounds of the bol.com check's
// runs. A round is compared if both groups have a run of it that is valid,
// not throttled and at most 1% degraded (a degraded response skips work, so
// a run that degrades more costs less than the work it was asked for);
// flagged runs are compared and counted.
func pairRounds(bol []scaleRun, a, b string) pairedReading {
	byRound := func(g string) map[int]scaleRun {
		m := map[int]scaleRun{}
		for _, r := range bol {
			if r.Group == g {
				m[r.Round] = r
			}
		}
		return m
	}
	ra, rb := byRound(a), byRound(b)
	usable := func(r scaleRun) bool { return r.Valid && !r.throttled() && r.Degraded <= 0.01 }
	var out pairedReading
	for round := 1; round <= bolRounds; round++ {
		x, okA := ra[round]
		y, okB := rb[round]
		if !okA || !okB || !usable(x) || !usable(y) {
			out.Excluded++
			continue
		}
		out.Rounds = append(out.Rounds, round)
		if x.Noisy || y.Noisy {
			out.Noisy++
		}
	}
	for _, f := range pairFigures {
		va, vb := map[int]float64{}, map[int]float64{}
		for _, round := range out.Rounds {
			if x, y := f.of(ra[round]), f.of(rb[round]); x != nil && y != nil {
				va[round], vb[round] = *x, *y
			}
		}
		var d paired
		if rs := ratios(va, vb); len(rs) > 0 {
			d = describePaired(rs)
		}
		out.Figures = append(out.Figures, d)
	}
	return out
}

// showP formats a test's p, "none" where the test could not be made.
func showP(v *float64) string {
	if v == nil {
		return "none"
	}
	return fmt.Sprintf("%.4f", *v)
}

// pairedTable writes reading 7's rows for one machine and returns its
// readings, one for each of scalePairs.
func pairedTable(w *strings.Builder, bol []scaleRun) []pairedReading {
	var readings []pairedReading
	for _, pair := range scalePairs {
		pr := pairRounds(bol, pair[0], pair[1])
		readings = append(readings, pr)
		fmt.Fprintf(w, "| Pair | Figure | Rounds | Median ratio | 95%% interval | Signed-rank p |\n|---|---|---|---|---|---|\n")
		for i, f := range pairFigures {
			d := pr.Figures[i]
			if d.N == 0 {
				fmt.Fprintf(w, "| %s over %s | %s | 0 | missing | missing | none |\n", pair[0], pair[1], f.name)
				continue
			}
			fmt.Fprintf(w, "| %s over %s | %s | %d | %.3f | %.3f to %.3f | %s |\n", pair[0], pair[1], f.name, d.N, d.Median, d.Lo, d.Hi, showP(d.P))
		}
		fmt.Fprintf(w, "\n%s over %s: %d rounds compared, %d left out (a run missing, invalid, throttled or more than 1%% degraded), %d compared with a flagged run.\n\n", pair[0], pair[1], len(pr.Rounds), pr.Excluded, pr.Noisy)
	}
	return readings
}

// median of the values that exist, and how many do not.
func medianExisting(vs []*float64) (*float64, int) {
	var got []float64
	for _, v := range vs {
		if v != nil {
			got = append(got, *v)
		}
	}
	if len(got) == 0 {
		return nil, len(vs)
	}
	slices.Sort(got)
	m := got[len(got)/2]
	if len(got)%2 == 0 {
		m = (got[len(got)/2-1] + got[len(got)/2]) / 2
	}
	return &m, len(vs) - len(got)
}

func entry(m map[string]float64, k string) *float64 {
	if v, ok := m[k]; ok {
		return &v
	}
	return nil
}

// replicasCPU is the replicas' CPU per recommendation summed over the
// processes named annshard-*, nil unless all four were read. It adds them
// in the order of their names: a floating-point sum depends on the order,
// and a map's changes from one call to the next.
func replicasCPU(r scaleRun) *float64 {
	var sum float64
	n := 0
	for _, name := range slices.Sorted(maps.Keys(r.CPU)) {
		if strings.HasPrefix(name, "annshard-") {
			sum += r.CPU[name]
			n++
		}
	}
	if n != 4 {
		return nil
	}
	return &sum
}

func p(v float64) *float64 { return &v }

// scaleTable writes the stage's tables and readings from the runs of the
// grid and of the bol.com check.
func scaleTable(w *strings.Builder, grid, bol []scaleRun) {
	all := append(slices.Clone(grid), bol...)
	byGroupRate := map[string]map[float64][]scaleRun{}
	for _, r := range all {
		if byGroupRate[r.Group] == nil {
			byGroupRate[r.Group] = map[float64][]scaleRun{}
		}
		byGroupRate[r.Group][r.Rate] = append(byGroupRate[r.Group][r.Rate], r)
	}

	fmt.Fprintf(w, "## Runs\n\n| Run | Group | Rate | Valid | Noisy | p50 | p90 | p99 | Degraded | Gateway CPU ms/rec | Replicas CPU ms/rec | Gateway RSS ready MB | Gateway RSS end MB | Gateway VmHWM MB | Largest replica VmHWM MB | Gateway ready s | Throttled periods | Attempt | Runs set aside for throttling | Problems |\n|%s\n", strings.Repeat("---|", 20))
	for _, r := range all {
		var hwm *float64
		for n, v := range r.HWM {
			if strings.HasPrefix(n, "annshard-") && (hwm == nil || v > *hwm) {
				hwm = p(v)
			}
		}
		fmt.Fprintf(w, "| %s | %s | %.0f | %v | %v | %.2f | %.2f | %.2f | %.2f%% | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s |\n", r.Name, r.Group, r.Rate, r.Valid, r.Noisy,
			r.P50, r.P90, r.P99, 100*r.Degraded, show(entry(r.CPU, "gateway"), 1, "%.3f"), show(replicasCPU(r), 1, "%.3f"),
			show(entry(r.RSSReady, "gateway"), 1.0/(1<<20), "%.0f"), show(entry(r.RSSEnd, "gateway"), 1.0/(1<<20), "%.0f"),
			show(entry(r.HWM, "gateway"), 1.0/(1<<20), "%.0f"), show(hwm, 1.0/(1<<20), "%.0f"), show(r.ReadyS, 1, "%.1f"), show(r.Throttled, 1, "%.0f"), show(r.Attempt, 1, "%.0f"), show(r.Reruns, 1, "%.0f"), strings.Join(r.Problems, "; "))
	}

	fmt.Fprintf(w, "\n## Reading 1: the bol.com check, 1,000 requests/s, runs in round order\n\n| Group | Verdict | p90 of each run | p99 of each run | Degraded, each run |\n|---|---|---|---|---|\n")
	for _, g := range scaleGroups {
		runs := ofGroup(bol, g)
		if len(runs) == 0 {
			continue
		}
		var p90, p99, deg []string
		for _, r := range runs {
			p90 = append(p90, fmt.Sprintf("%.2f", r.P90))
			p99 = append(p99, fmt.Sprintf("%.2f", r.P99))
			deg = append(deg, fmt.Sprintf("%.2f%%", 100*r.Degraded))
		}
		fmt.Fprintf(w, "| %s | %s | %s | %s | %s |\n", g, bolVerdict(runs), strings.Join(p90, " / "), strings.Join(p99, " / "), strings.Join(deg, " / "))
	}

	fmt.Fprintf(w, "\n## Reading 2: headline\n\n")
	heads := map[string]*float64{}
	capped := map[string]bool{} // the headline is 4,000 or more
	for _, g := range []string{"s1m", "s26k"} {
		var text string
		heads[g], capped[g], text = headline(grid, g)
		fmt.Fprintf(w, "- %s: %s\n", g, text)
	}
	switch a, b := heads["s1m"], heads["s26k"]; {
	case a == nil || b == nil || capped["s1m"] && capped["s26k"]:
		fmt.Fprintf(w, "- s1m minus s26k: missing\n")
	case capped["s1m"]:
		fmt.Fprintf(w, "- s1m minus s26k: at least %g requests/s\n", *a-*b)
	case capped["s26k"]:
		fmt.Fprintf(w, "- s1m minus s26k: at most %g requests/s\n", *a-*b)
	default:
		fmt.Fprintf(w, "- s1m minus s26k: %g requests/s\n", *a-*b)
	}

	// Reading 3 takes 1,000 requests/s from the bol.com check only, though
	// a bisection may run it in the grid too.
	costRuns := map[string]map[float64][]scaleRun{}
	for _, r := range append(slices.DeleteFunc(slices.Clone(grid), func(r scaleRun) bool { return r.Rate == 1000 }), bol...) {
		if costRuns[r.Group] == nil {
			costRuns[r.Group] = map[float64][]scaleRun{}
		}
		costRuns[r.Group][r.Rate] = append(costRuns[r.Group][r.Rate], r)
	}
	fmt.Fprintf(w, "\n## Reading 3: cost, medians over each group's runs at a rate, 1,000 from the bol.com check\n\n| Rate | Group | Runs | Gateway CPU ms/rec | Replicas CPU ms/rec | p90 | p99 |\n|---|---|---|---|---|---|---|\n")
	type cost struct{ gw, rep, p90, p99 *float64 }
	costs := map[string]map[float64]cost{}
	for _, rate := range costRates {
		for _, g := range scaleGroups {
			runs := costRuns[g][rate]
			if len(runs) == 0 {
				continue
			}
			var gw, rep, p90s, p99s []*float64
			for _, r := range runs {
				gw = append(gw, entry(r.CPU, "gateway"))
				rep = append(rep, replicasCPU(r))
				p90s = append(p90s, p(r.P90))
				p99s = append(p99s, p(r.P99))
			}
			var c cost
			var miss [2]int
			c.gw, miss[0] = medianExisting(gw)
			c.rep, miss[1] = medianExisting(rep)
			c.p90, _ = medianExisting(p90s)
			c.p99, _ = medianExisting(p99s)
			if costs[g] == nil {
				costs[g] = map[float64]cost{}
			}
			costs[g][rate] = c
			note := ""
			if miss[0]+miss[1] > 0 {
				note = fmt.Sprintf(" (%d gateway and %d replica readings missing)", miss[0], miss[1])
			}
			fmt.Fprintf(w, "| %.0f | %s | %d%s | %s | %s | %s | %s |\n", rate, g, len(runs), note, show(c.gw, 1, "%.3f"), show(c.rep, 1, "%.3f"), show(c.p90, 1, "%.2f"), show(c.p99, 1, "%.2f"))
		}
	}
	fmt.Fprintf(w, "\ns1m over s26k:\n\n| Rate | Gateway CPU | Replicas CPU | p90 | p99 |\n|---|---|---|---|---|\n")
	ratio := func(a, b *float64) *float64 {
		if a == nil || b == nil || *b == 0 {
			return nil
		}
		return p(*a / *b)
	}
	for _, rate := range costRates {
		a, okA := costs["s1m"][rate]
		b, okB := costs["s26k"][rate]
		if !okA || !okB {
			continue
		}
		fmt.Fprintf(w, "| %.0f | %s | %s | %s | %s |\n", rate, show(ratio(a.gw, b.gw), 1, "%.2f"), show(ratio(a.rep, b.rep), 1, "%.2f"), show(ratio(a.p90, b.p90), 1, "%.2f"), show(ratio(a.p99, b.p99), 1, "%.2f"))
	}

	fmt.Fprintf(w, "\n## Reading 4: memory per process, MB, over every run of a group, grid and bol.com check\n\n| Group | Process | Median RSS before load | Median RSS at the end | Largest VmHWM |\n|---|---|---|---|---|\n")
	for _, g := range scaleGroups {
		procs := map[string]bool{}
		var runs []scaleRun
		for _, rs := range byGroupRate[g] {
			runs = append(runs, rs...)
		}
		for _, r := range runs {
			for n := range r.HWM {
				procs[n] = true
			}
		}
		for _, n := range slices.Sorted(maps.Keys(procs)) {
			var ready, end []*float64
			var top *float64
			for _, r := range runs {
				ready = append(ready, entry(r.RSSReady, n))
				end = append(end, entry(r.RSSEnd, n))
				if v := entry(r.HWM, n); v != nil && (top == nil || *v > *top) {
					top = v
				}
			}
			a, _ := medianExisting(ready)
			b, _ := medianExisting(end)
			fmt.Fprintf(w, "| %s | %s | %s | %s | %s |\n", g, n, show(a, 1.0/(1<<20), "%.0f"), show(b, 1.0/(1<<20), "%.0f"), show(top, 1.0/(1<<20), "%.0f"))
		}
	}

	fmt.Fprintf(w, "\n## Reading 7: paired ratios at 1,000 requests/s, by round of the bol.com check\n\n")
	pairedTable(w, bol)
}
