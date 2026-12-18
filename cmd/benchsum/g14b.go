package main

import (
	"cmp"
	"errors"
	"fmt"
	"math"
	"slices"
	"strings"
)

// The readings of Stream state at production cost (G14 B, D069) in compose,
// and of Freshness under load (R3, D075), from the runs of the grid and its
// bisections, all of one boot and one commit (docs/BENCHMARK_PROTOCOL.md).

// g14bGroups are G14 B's groups, in the order of a step's first block.
var g14bGroups = []string{"off", "scan", "live"}

// g14bRates are the grid's first four rates, where readings 2 to 4 are taken.
var g14bRates = []float64{100, 200, 400, 800}

// freshPredicted are R3's predictions for each path, in ms: its p50 and
// p99 at most these in each run up to its group's headline.
var freshPredicted = map[string][2]float64{"stream": {5, 25}, "ingest": {10, 50}}

// freshBound is the pass rule's bound on each path's p99, in ms.
const freshBound = 1000.0

// groupHeadline is a group's headline, decided once the group is done: none if
// rate is 0, and at least 4,000 requests/s if rate is 4,000.
type groupHeadline struct {
	decided bool
	rate    float64
}

func (h groupHeadline) String() string {
	switch {
	case !h.decided:
		return "not decided"
	case h.rate == 0:
		return "none"
	case h.rate >= 4000:
		return "4000 or more"
	}
	return fmt.Sprintf("%g", h.rate)
}

// minus is h's headline minus o's: missing unless both have one, and
// bounded on one side where one is 4,000 or more.
func (h groupHeadline) minus(o groupHeadline) string {
	switch {
	case !h.decided || !o.decided || h.rate == 0 || o.rate == 0:
		return "missing"
	case h.rate >= 4000 && o.rate >= 4000:
		return "missing (both 4000 or more)"
	case h.rate >= 4000:
		return fmt.Sprintf("%+g or more", h.rate-o.rate)
	case o.rate >= 4000:
		return fmt.Sprintf("%+g or less", h.rate-o.rate)
	}
	return fmt.Sprintf("%+g", h.rate-o.rate)
}

// upTo reports whether a run at rate is at or below the headline.
func (h groupHeadline) upTo(rate float64) bool { return h.decided && h.rate > 0 && rate <= h.rate }

// paths are the freshness paths of a group's runs: off keeps no stream state.
func paths(group string) []string {
	if group == "off" {
		return []string{"ingest"}
	}
	return []string{"stream", "ingest"}
}

func (r streamRun) fresh(path string) *freshness {
	if path == "stream" {
		return r.StreamFresh
	}
	return r.IngestFresh
}

func showUpper(u *upper) string {
	switch {
	case u == nil:
		return "missing"
	case math.IsInf(float64(*u), 1):
		return "+Inf"
	}
	return fmt.Sprintf("%.3f", float64(*u))
}

// g14bReport writes the runs' tables, G14 B's readings 1 to 4 and R3's
// readings of freshness.
func g14bReport(w *strings.Builder, runs []streamRun) error {
	if len(runs) == 0 {
		return errors.New("no runs")
	}
	boot, commit := runs[0].Boot, runs[0].Commit
	for _, r := range runs {
		if r.Boot != boot || r.Commit != commit {
			return fmt.Errorf("%s: boot %s, commit %s; the readings take runs of one boot, %s, and one commit, %s", r.Name, r.Boot, r.Commit, boot, commit)
		}
		if !slices.Contains(g14bGroups, r.Group) {
			return fmt.Errorf("%s: group %q, want off, scan or live", r.Name, r.Group)
		}
	}
	streamTable(w, runs, false)
	fmt.Fprintln(w)
	freshTable(w, runs)
	heads := map[string]groupHeadline{}
	for _, g := range g14bGroups {
		_, done, h, err := streamNext(runs, g, boot)
		if err != nil {
			return err
		}
		heads[g] = groupHeadline{done, h}
	}
	fmt.Fprintf(w, "\nReading 1. Headlines: off %s, scan %s, live %s; live minus scan %s; live minus off %s.\n",
		heads["off"], heads["scan"], heads["live"], heads["live"].minus(heads["scan"]), heads["live"].minus(heads["off"]))
	at := map[string]map[float64][]streamRun{}
	for _, g := range g14bGroups {
		at[g] = map[float64][]streamRun{}
	}
	for _, r := range runs {
		at[r.Group][r.Rate] = append(at[r.Group][r.Rate], r)
	}
	for _, rate := range g14bRates {
		fmt.Fprintf(w, "\n%g recommend requests/s:\n\n", rate)
		g14bReadings(w, map[string][]streamRun{"off": at["off"][rate], "scan": at["scan"][rate], "live": at["live"][rate]})
	}
	freshReadings(w, runs, heads)
	return nil
}

// spread is the median and range of f over runs, ok only if every run has
// a value.
func spread(runs []streamRun, f func(streamRun) *float64) (med, lo, hi float64, ok bool) {
	vs := make([]*float64, len(runs))
	var got []float64
	for i, r := range runs {
		vs[i] = f(r)
		if vs[i] != nil {
			got = append(got, *vs[i])
		}
	}
	med, n := medianOf(vs)
	if n == 0 || n < len(runs) {
		return 0, 0, 0, false
	}
	return med, slices.Min(got), slices.Max(got), true
}

// g14bReadings writes readings 2 to 4 at one of the grid's first four rates.
func g14bReadings(w *strings.Builder, at map[string][]streamRun) {
	var notes []string
	clean := map[string]bool{} // every run at the rate valid, unflagged and at most 1% degraded
	few := map[string]bool{}   // every run at the rate at most 1% degraded
	for _, g := range g14bGroups {
		clean[g], few[g] = len(at[g]) > 0, len(at[g]) > 0
		if len(at[g]) != 3 {
			notes = append(notes, fmt.Sprintf("%s has %d runs, want 3", g, len(at[g])))
		}
		for _, r := range at[g] {
			if !r.Valid || r.Noisy {
				notes = append(notes, fmt.Sprintf("%s valid %v noisy %v", r.Name, r.Valid, r.Noisy))
			}
			clean[g] = clean[g] && r.Valid && !r.Noisy && r.Answers > 0 && r.Degraded <= 0.01
			few[g] = few[g] && r.Answers > 0 && r.Degraded <= 0.01
		}
	}
	gateway := func(r streamRun) *float64 { return cpuOf(r, "gateway") }
	var parts []string
	for _, g := range g14bGroups {
		c, cLo, cHi, okC := spread(at[g], gateway)
		p, pLo, pHi, okP := spread(at[g], p99Of)
		cpu, lat := "missing", "missing"
		if okC {
			cpu = fmt.Sprintf("%.3f ms (%.3f to %.3f)", c, cLo, cHi)
		}
		if okP {
			lat = fmt.Sprintf("%.2f ms (%.2f to %.2f)", p, pLo, pHi)
		}
		parts = append(parts, fmt.Sprintf("%s gateway CPU per recommendation %s, p99 %s", g, cpu, lat))
	}
	judged := "not judged: a run of scan or live is invalid, flagged or more than 1% degraded"
	switch {
	case len(at["scan"]) == 0 || len(at["live"]) == 0:
		judged = "missing, scan or live did not run at this rate"
	case clean["scan"] && clean["live"]:
		judge := func(f func(streamRun) *float64) string {
			_, sLo, sHi, okS := spread(at["scan"], f)
			_, lLo, lHi, okL := spread(at["live"], f)
			switch {
			case !okS || !okL:
				return "missing"
			case lHi < sLo:
				return "live lower"
			case lLo > sHi:
				return "live higher"
			}
			return "no difference shown"
		}
		judged = fmt.Sprintf("gateway CPU %s, p99 %s", judge(gateway), judge(p99Of))
	}
	fmt.Fprintf(w, "- Reading 2: %s; live against scan: %s.\n", strings.Join(parts, "; "), judged)
	diff := func(f func(streamRun) *float64) string {
		a, _, _, okA := spread(at["live"], f)
		b, _, _, okB := spread(at["scan"], f)
		if !okA || !okB {
			return "missing"
		}
		return fmt.Sprintf("%+.0f MB", (a-b)*1e-6)
	}
	var peaks []string
	for _, g := range g14bGroups {
		peak := "missing"
		if _, _, hi, ok := spread(at[g], func(r streamRun) *float64 { return r.Memory.PeakRSS }); ok {
			peak = fmt.Sprintf("%.0f MB", hi*1e-6)
		}
		peaks = append(peaks, g+" "+peak)
	}
	fmt.Fprintf(w, "- Reading 3: live minus scan, RSS before loadgen %s, heap in use %s; highest peak RSS %s.\n",
		diff(func(r streamRun) *float64 { return r.Memory.ReadyRSS }), diff(func(r streamRun) *float64 { return r.Memory.ReadyHeap }), strings.Join(peaks, ", "))
	var kafka []string
	for _, g := range g14bGroups {
		k := "missing"
		if m, _, _, ok := spread(at[g], func(r streamRun) *float64 { return cpuOf(r, "kafka") }); ok {
			k = fmt.Sprintf("%.3f ms", m)
		}
		kafka = append(kafka, g+" "+k)
	}
	var pairs []string
	for _, pair := range [][2]string{{"off", "scan"}, {"off", "live"}, {"scan", "live"}} {
		a, b := pair[0], pair[1]
		if len(at[a]) == 0 || len(at[b]) == 0 {
			pairs = append(pairs, fmt.Sprintf("%s and %s missing", a, b))
			continue
		}
		if !few[a] || !few[b] {
			pairs = append(pairs, fmt.Sprintf("%s and %s not judged (a run more than 1%% degraded)", a, b))
			continue
		}
		var anomalies []string
		for _, sh := range shards {
			aLo, aHi, okA := perCallRange(at[a], sh)
			bLo, bHi, okB := perCallRange(at[b], sh)
			switch {
			case !okA || !okB:
				anomalies = append(anomalies, "shard "+sh+" missing")
			case aHi < bLo || bHi < aLo:
				anomalies = append(anomalies, "shard "+sh)
			}
		}
		v := "no anomaly"
		if len(anomalies) > 0 {
			v = "measurement anomaly: " + strings.Join(anomalies, ", ")
		}
		pairs = append(pairs, fmt.Sprintf("%s and %s %s", a, b, v))
	}
	fmt.Fprintf(w, "- Reading 4: median Kafka CPU per recommendation %s; replicas' CPU per call: %s.\n", strings.Join(kafka, ", "), strings.Join(pairs, "; "))
	if len(notes) > 0 {
		fmt.Fprintf(w, "- Marked: %s.\n", strings.Join(notes, "; "))
	}
}

// freshTable writes each run's freshness, the cloud record and the noise
// rule's attempt.
func freshTable(w *strings.Builder, runs []streamRun) {
	fmt.Fprintln(w, "| Rate | Run | Attempt | Run again for throttling | Throttled periods | Clock step ms | Accepted | Stream observed | Stream p50 ms | Stream p99 ms | Stream max ms | Ingest observed | Ingest p50 ms | Ingest p99 ms | Ingest max ms | Freshness valid |")
	fmt.Fprintln(w, "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
	rs := slices.Clone(runs)
	slices.SortFunc(rs, func(a, b streamRun) int { return cmp.Or(cmp.Compare(a.Rate, b.Rate), cmp.Compare(a.Name, b.Name)) })
	for _, r := range rs {
		cols := []string{fmt.Sprintf("%.0f", r.Rate), r.Name, show(r.Attempt, 1, "%.0f"), show(r.Reruns, 1, "%.0f"), show(r.Throttled, 1, "%.0f"), show(r.ClockStepMS, 1, "%.3f")}
		accepted := "missing"
		for _, f := range []*freshness{r.StreamFresh, r.IngestFresh} {
			if f != nil {
				accepted = fmt.Sprintf("%.0f", f.Accepted)
			}
		}
		cols = append(cols, accepted)
		for _, path := range []string{"stream", "ingest"} {
			f := r.fresh(path)
			switch {
			case f == nil && !slices.Contains(paths(r.Group), path):
				cols = append(cols, "", "", "", "")
			case f == nil:
				cols = append(cols, "missing", "missing", "missing", "missing")
			default:
				cols = append(cols, fmt.Sprintf("%.0f", f.Observed), showUpper(f.P50), showUpper(f.P99), showUpper(f.Max))
			}
		}
		valid := fmt.Sprint(r.freshValid())
		if len(r.FreshProblems) > 0 {
			valid += " (" + strings.Join(r.FreshProblems, "; ") + ")"
		}
		fmt.Fprintf(w, "| %s | %s |\n", strings.Join(cols, " | "), valid)
	}
}

// freshReadings writes R3's readings: each group's freshness over its runs
// up to its headline against the predictions, whether live's headline is
// above scan's, and the pass rule. A path that had not caught up fails the
// rule, its p99 counted as above the bound. Any other run whose freshness
// is not valid is listed apart, and while one is, or no group has a
// headline, the rule is not judged unless a run fails it.
func freshReadings(w *strings.Builder, runs []streamRun, heads map[string]groupHeadline) {
	fmt.Fprintln(w, "\nFreshness (R3, D075), over each group's runs up to its headline that are valid and unflagged; quantiles are bucket upper bounds:")
	fmt.Fprintln(w)
	var fails, left []string
	decided, headed, empty := true, false, false
	for _, g := range g14bGroups {
		h := heads[g]
		if !h.decided || h.rate == 0 {
			decided = decided && h.decided
			fmt.Fprintf(w, "- %s: headline %s, so no run is read.\n", g, h)
			continue
		}
		headed = true
		var counted []streamRun
		for _, r := range runs {
			if r.Group != g || !h.upTo(r.Rate) || !r.Valid || r.Noisy {
				continue
			}
			for _, path := range paths(g) {
				if f := r.fresh(path); f != nil && !f.caughtUp() {
					fails = append(fails, fmt.Sprintf("%s %s not caught up (%.0f of %.0f events)", r.Name, path, f.Total, f.Accepted))
				}
			}
			if !r.freshJudged() {
				left = append(left, fmt.Sprintf("%s (%s)", r.Name, strings.Join(append(slices.Clone(r.FreshProblems), missingClock(r)...), "; ")))
				continue
			}
			counted = append(counted, r)
		}
		empty = empty || len(counted) == 0
		var ps []string
		for _, path := range paths(g) {
			var p50, p99, mx float64
			var misses []string
			behind := false
			for _, r := range counted {
				f := r.fresh(path)
				var a, b, c float64
				if f.Observed > 0 {
					a, b, c = float64(*f.P50), float64(*f.P99), float64(*f.Max)
				}
				if !f.caughtUp() {
					// Its events not yet observed are older than 120 s,
					// above the last finite bound.
					behind, c = true, math.Inf(1)
				}
				p50, p99, mx = max(p50, a), max(p99, b), max(mx, c)
				if !f.caughtUp() || a > freshPredicted[path][0] || b > freshPredicted[path][1] {
					misses = append(misses, r.Name)
				}
				if f.caughtUp() && b > freshBound {
					fails = append(fails, fmt.Sprintf("%s %s p99 %s ms", r.Name, path, showUpper(f.P99)))
				}
			}
			held := "held"
			switch {
			case len(counted) == 0:
				held = "no run"
			case len(misses) > 0:
				held = "not held (" + strings.Join(misses, ", ") + ")"
			}
			p99s := showUpper((*upper)(&p99))
			if behind && p99 <= freshBound {
				p99s = fmt.Sprintf("above %g", freshBound)
			}
			pred := freshPredicted[path]
			ps = append(ps, fmt.Sprintf("%s path highest p50 %s ms, p99 %s ms, max %s ms; p50 ≤ %g ms and p99 ≤ %g ms %s",
				path, showUpper((*upper)(&p50)), p99s, showUpper((*upper)(&mx)), pred[0], pred[1], held))
		}
		fmt.Fprintf(w, "- %s, headline %s, %d runs read: %s.\n", g, h, len(counted), strings.Join(ps, "; "))
	}
	above := "missing"
	if s, l := heads["scan"], heads["live"]; s.decided && l.decided {
		switch {
		case l.rate == 0:
			above = "not held (live has no headline)"
		case s.rate >= 4000:
			above = "not shown (scan's is 4000 or more)"
		case l.rate > s.rate:
			above = "held"
		default:
			above = "not held"
		}
	}
	fmt.Fprintf(w, "- Live's headline above scan's: %s.\n", above)
	verdict := "pass"
	switch {
	case !decided:
		verdict = "not judged: a headline is not decided"
	case len(fails) > 0:
		verdict = "fail: " + strings.Join(fails, "; ")
	case !headed:
		verdict = "not judged: no group has a headline"
	case len(left) > 0:
		verdict = "not judged: a run's freshness is not valid"
	case empty:
		verdict = "not judged: a group with a headline has no run read"
	}
	fmt.Fprintf(w, "\nPass rule, every such run's p99 ≤ %g ms on each of its paths: %s.\n", freshBound, verdict)
	if len(left) > 0 {
		fmt.Fprintf(w, "Valid, unflagged runs up to a headline whose freshness is not valid: %s.\n", strings.Join(left, "; "))
	}
}

// missingClock names a missing clock record, which freshValid requires and
// FreshProblems does not list when the run recorded no clock at all.
func missingClock(r streamRun) []string {
	if r.ClockStepMS == nil && len(r.FreshProblems) == 0 {
		return []string{"no clock record"}
	}
	return nil
}
