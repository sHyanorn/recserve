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

// The scale stage (docs/BENCHMARK_PROTOCOL.md, Scale (G19 R1, D073)): the
// gateway and the replicas run as processes, read from /proc. A reading
// that could not be taken is missing, never 0.

// scaleGroups are the groups of the scale stage, in table order: the
// 1M-item and 25,612-item synthetic catalogues, Video_Games (the real
// control) and the 1M-item catalogue searched exactly.
var scaleGroups = []string{"s1m", "s26k", "vg", "s1m-exact"}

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
}

// summarizeScale reads a run of group serving version: PREFIX.json, the
// loadgen report; raw, its samples; PREFIX.noise-before.json and
// -after.json; PREFIX.boot and .commit; PREFIX.ready.proc, .at0.proc and
// .at1.proc, the processes' /proc snapshots just before loadgen starts,
// when the window starts and once loadgen has stopped (parseProc); and
// PREFIX.ready_s, if the gateway's time to ready was taken. The run is
// invalid if loadgen's checks fail, a recommendation names another
// version, or a process is missing at either end of the window or was
// replaced in it.
func summarizeScale(prefix, raw, group, version string) (scaleRun, error) {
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
	s := scaleRun{Name: filepath.Base(prefix), Group: group, Version: version, Rate: r.Target, Valid: r.Valid,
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
	if data, err := optional(prefix + ".ready_s"); err != nil {
		return scaleRun{}, err
	} else if data != nil {
		v, err := strconv.ParseFloat(strings.TrimSpace(string(data)), 64)
		if err != nil {
			return scaleRun{}, fmt.Errorf("%s.ready_s: %w", prefix, err)
		}
		s.ReadyS = &v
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

// bolPass is the bol.com check of a group's runs at 1,000 requests/s: three
// runs, each valid and unflagged, with p90 ≤ 50 ms and at most 1% of its
// recommendations degraded.
func bolPass(runs []scaleRun) bool {
	if len(runs) != 3 {
		return false
	}
	for _, r := range runs {
		if !r.Valid || r.Noisy || r.P90 > 50 || r.Degraded > 0.01 {
			return false
		}
	}
	return true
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
// processes named annshard-*, nil unless all four were read.
func replicasCPU(r scaleRun) *float64 {
	var sum float64
	n := 0
	for name, v := range r.CPU {
		if strings.HasPrefix(name, "annshard-") {
			sum += v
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

	fmt.Fprintf(w, "## Runs\n\n| Run | Group | Rate | Valid | Noisy | p50 | p90 | p99 | Degraded | Gateway CPU ms/rec | Replicas CPU ms/rec | Gateway RSS ready MB | Gateway RSS end MB | Gateway VmHWM MB | Largest replica VmHWM MB | Gateway ready s | Problems |\n|%s\n", strings.Repeat("---|", 17))
	for _, r := range all {
		var hwm *float64
		for n, v := range r.HWM {
			if strings.HasPrefix(n, "annshard-") && (hwm == nil || v > *hwm) {
				hwm = p(v)
			}
		}
		fmt.Fprintf(w, "| %s | %s | %.0f | %v | %v | %.2f | %.2f | %.2f | %.2f%% | %s | %s | %s | %s | %s | %s | %s | %s |\n", r.Name, r.Group, r.Rate, r.Valid, r.Noisy,
			r.P50, r.P90, r.P99, 100*r.Degraded, show(entry(r.CPU, "gateway"), 1, "%.3f"), show(replicasCPU(r), 1, "%.3f"),
			show(entry(r.RSSReady, "gateway"), 1.0/(1<<20), "%.0f"), show(entry(r.RSSEnd, "gateway"), 1.0/(1<<20), "%.0f"),
			show(entry(r.HWM, "gateway"), 1.0/(1<<20), "%.0f"), show(hwm, 1.0/(1<<20), "%.0f"), show(r.ReadyS, 1, "%.1f"), strings.Join(r.Problems, "; "))
	}

	fmt.Fprintf(w, "\n## Reading 1: the bol.com check, 1,000 requests/s\n\n| Group | Verdict | p90 of each run | p99 of each run | Degraded, each run |\n|---|---|---|---|---|\n")
	for _, g := range scaleGroups {
		var runs []scaleRun
		for _, r := range bol {
			if r.Group == g {
				runs = append(runs, r)
			}
		}
		if len(runs) == 0 {
			continue
		}
		var p90, p99, deg []string
		for _, r := range runs {
			p90 = append(p90, fmt.Sprintf("%.2f", r.P90))
			p99 = append(p99, fmt.Sprintf("%.2f", r.P99))
			deg = append(deg, fmt.Sprintf("%.2f%%", 100*r.Degraded))
		}
		v := map[bool]string{true: "pass", false: "fail"}[bolPass(runs)]
		if len(runs) != 3 {
			v = fmt.Sprintf("not judged: %d runs", len(runs))
		}
		fmt.Fprintf(w, "| %s | %s | %s | %s | %s |\n", g, v, strings.Join(p90, " / "), strings.Join(p99, " / "), strings.Join(deg, " / "))
	}

	fmt.Fprintf(w, "\n## Reading 2: headline\n\n")
	heads := map[string]*float64{}
	capped := map[string]bool{} // the headline is 4,000 or more
	for _, g := range []string{"s1m", "s26k"} {
		var runs []scaleRun
		for _, r := range grid {
			if r.Group == g {
				runs = append(runs, r)
			}
		}
		if len(runs) == 0 {
			fmt.Fprintf(w, "- %s: no runs\n", g)
			continue
		}
		next, done, h, err := scaleNext(runs, g, runs[0].Boot)
		switch {
		case err != nil:
			fmt.Fprintf(w, "- %s: %v\n", g, err)
		case !done:
			fmt.Fprintf(w, "- %s: not decided, next rate %g\n", g, next)
		case h == 0:
			fmt.Fprintf(w, "- %s: no headline\n", g)
		case h >= 4000:
			heads[g], capped[g] = p(h), true
			fmt.Fprintf(w, "- %s: 4000 requests/s or more\n", g)
		default:
			heads[g] = p(h)
			fmt.Fprintf(w, "- %s: %g requests/s\n", g, h)
		}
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
}
