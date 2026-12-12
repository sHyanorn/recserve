package main

import (
	"fmt"
	"maps"
	"os"
	"path/filepath"
	"slices"
	"strings"
)

// The scale stage across rented machines (docs/BENCHMARK_PROTOCOL.md, Scale,
// amendment of 2026-12-12): each machine's readings side by side, and what
// the machines agree on.

// minPairRounds is the least number of rounds a pair needs on a machine for
// that machine to count toward a conclusion.
const minPairRounds = 8

// minMachines is the least number of machines a conclusion needs.
const minMachines = 3

// scaleMachine is one machine's results, from its directory
// bench-results/r1/<name>: env.txt, grid/ and bol/.
type scaleMachine struct {
	Name      string
	CPUs      []string // the distinct "cpu:" lines of its environment records
	Grid, Bol []scaleRun
}

// commits returns the distinct commits of the machine's runs, sorted.
func (m scaleMachine) commits() []string {
	set := map[string]bool{}
	for _, r := range slices.Concat(m.Grid, m.Bol) {
		set[r.Commit] = true
	}
	return slices.Sorted(maps.Keys(set))
}

// sameHost returns two machines that have runs of one boot, the first found
// in the machines' order: a boot is the host kernel's, so they ran on one
// host.
func sameHost(ms []scaleMachine) (a, b string, ok bool) {
	seen := map[string]string{}
	for _, m := range ms {
		boots := map[string]bool{}
		for _, r := range slices.Concat(m.Grid, m.Bol) {
			boots[r.Boot] = true
		}
		for _, boot := range slices.Sorted(maps.Keys(boots)) {
			if first, dup := seen[boot]; dup {
				return first, m.Name, true
			}
		}
		for boot := range boots {
			seen[boot] = m.Name
		}
	}
	return "", "", false
}

func readScaleMachine(dir string) (scaleMachine, error) {
	m := scaleMachine{Name: filepath.Base(filepath.Clean(dir))}
	if _, err := os.Stat(dir); err != nil {
		return m, err
	}
	env, err := optional(filepath.Join(dir, "env.txt"))
	if err != nil {
		return m, err
	}
	for line := range strings.Lines(string(env)) {
		if v, ok := strings.CutPrefix(strings.TrimSpace(line), "cpu: "); ok && !slices.Contains(m.CPUs, v) {
			m.CPUs = append(m.CPUs, v)
		}
	}
	if m.Grid, err = readScaleRuns(filepath.Join(dir, "grid")); err != nil {
		return m, err
	}
	if m.Bol, err = readScaleRuns(filepath.Join(dir, "bol")); err != nil {
		return m, err
	}
	return m, nil
}

// conclude says what the machines agree on for one figure, from each
// machine's ratio of s1m over s26k and its A/A ratio, in the machines'
// order. s1m is higher if there are at least minMachines machines, each
// with at least minPairRounds rounds in both pairs, and on every one the
// ratio's interval lies above 1 and above the A/A interval; lower, the
// same below. Anything else is no conclusion, with the first reason found.
func conclude(names []string, ratio, aa []paired) string {
	if len(names) < minMachines {
		return fmt.Sprintf("no conclusion: %d machines, fewer than %d", len(names), minMachines)
	}
	higher, lower := 0, 0
	var medians []string
	for i, n := range names {
		r, a := ratio[i], aa[i]
		if r.N < minPairRounds || a.N < minPairRounds {
			return fmt.Sprintf("no conclusion: %s compares %d rounds and its A/A %d, fewer than %d", n, r.N, a.N, minPairRounds)
		}
		switch {
		case r.Lo > 1 && r.Lo > a.Hi:
			higher++
		case r.Hi < 1 && r.Hi < a.Lo:
			lower++
		default:
			return fmt.Sprintf("no conclusion: on %s the interval %.3f to %.3f is not on one side of 1 and of its A/A interval, %.3f to %.3f", n, r.Lo, r.Hi, a.Lo, a.Hi)
		}
		medians = append(medians, fmt.Sprintf("%.3f", r.Median))
	}
	switch len(names) {
	case higher:
		return fmt.Sprintf("s1m is higher than s26k on all %d machines: median ratios %s", higher, strings.Join(medians, ", "))
	case lower:
		return fmt.Sprintf("s1m is lower than s26k on all %d machines: median ratios %s", lower, strings.Join(medians, ", "))
	}
	return fmt.Sprintf("no conclusion: s1m is higher on %d machines and lower on %d", higher, lower)
}

// aaNotes names the machines whose A/A interval for a figure does not hold
// 1: two runs of one catalogue differ there by more than chance. The rule of
// conclude is the same for them.
func aaNotes(names []string, figure string, aa []paired) []string {
	var out []string
	for i, a := range aa {
		if a.N > 0 && (a.Lo > 1 || a.Hi < 1) {
			out = append(out, fmt.Sprintf("on %s the A/A interval of %s, %.3f to %.3f, does not hold 1", names[i], figure, a.Lo, a.Hi))
		}
	}
	return out
}

// scalePods writes the machines' readings 1, 2 and 7 side by side and the
// conclusions across them. Nothing is concluded from runs of more than one
// commit, or if two machines have runs of one boot.
func scalePods(w *strings.Builder, ms []scaleMachine) {
	names := make([]string, len(ms))
	commits := map[string]bool{}
	fmt.Fprintf(w, "## Machines\n\n| Machine | CPU | Commit | Grid runs | bol.com check runs |\n|---|---|---|---|---|\n")
	for i, m := range ms {
		names[i] = m.Name
		cpus := "missing"
		if len(m.CPUs) > 0 {
			cpus = strings.Join(m.CPUs, "; ")
		}
		commit := "missing"
		if cs := m.commits(); len(cs) > 0 {
			commit = strings.Join(cs, "; ")
			for _, c := range cs {
				commits[c] = true
			}
		}
		fmt.Fprintf(w, "| %s | %s | %s | %d | %d |\n", m.Name, cpus, commit, len(m.Grid), len(m.Bol))
	}
	head := "| " + strings.Join(names, " | ") + " |\n|---|" + strings.Repeat("---|", len(ms)) + "\n"

	fmt.Fprintf(w, "\n## Reading 1 on each machine: the bol.com check, 1,000 requests/s\n\n| Group %s", head)
	for _, g := range scaleGroups {
		fmt.Fprintf(w, "| %s |", g)
		for _, m := range ms {
			fmt.Fprintf(w, " %s |", bolVerdict(ofGroup(m.Bol, g)))
		}
		fmt.Fprintf(w, "\n")
	}

	fmt.Fprintf(w, "\n## Reading 2 on each machine: headline\n\n| Group %s", head)
	for _, g := range []string{"s1m", "s26k"} {
		fmt.Fprintf(w, "| %s |", g)
		for _, m := range ms {
			_, _, text := headline(m.Grid, g)
			fmt.Fprintf(w, " %s |", text)
		}
		fmt.Fprintf(w, "\n")
	}

	fmt.Fprintf(w, "\n## Reading 7 on each machine: paired ratios at 1,000 requests/s\n\n")
	// readings[k] are machine k's readings, one for each of scalePairs.
	readings := make([][]pairedReading, len(ms))
	for k, m := range ms {
		fmt.Fprintf(w, "%s:\n\n", m.Name)
		readings[k] = pairedTable(w, m.Bol)
	}

	fmt.Fprintf(w, "## Across machines: s1m against s26k at 1,000 requests/s\n\n")
	blocked := ""
	if len(commits) > 1 {
		blocked = fmt.Sprintf("the machines' runs are of %d commits", len(commits))
	} else if a, b, ok := sameHost(ms); ok {
		blocked = fmt.Sprintf("%s and %s have runs of one boot, so of one host", a, b)
	}
	var notes []string
	for i, f := range pairFigures {
		var ratio, aa []paired
		for _, rs := range readings {
			ratio = append(ratio, rs[0].Figures[i])
			aa = append(aa, rs[1].Figures[i])
		}
		notes = append(notes, aaNotes(names, f.name, aa)...)
		if blocked != "" {
			fmt.Fprintf(w, "- %s: no conclusion: %s\n", f.name, blocked)
			continue
		}
		fmt.Fprintf(w, "- %s: %s\n", f.name, conclude(names, ratio, aa))
	}
	for _, n := range notes {
		fmt.Fprintf(w, "- Note: %s\n", n)
	}
}
