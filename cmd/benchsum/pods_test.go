package main

import (
	"bytes"
	"os"
	"path/filepath"
	"slices"
	"strings"
	"testing"
)

// TestScaleOrderCommand pins the first machine's first rounds, as the runs
// take them from the command: a change of the generator or of the groups'
// list would change every machine's orders.
func TestScaleOrderCommand(t *testing.T) {
	for round, want := range map[string]string{
		"1":  "s26k vg s1m-exact s26k-aa s1m\n",
		"2":  "s26k s1m-exact s1m s26k-aa vg\n",
		"10": "s1m-exact s1m s26k vg s26k-aa\n",
	} {
		var out bytes.Buffer
		if err := run([]string{"scaleorder", "-machine", "pod-1", "-round", round}, &out); err != nil || out.String() != want {
			t.Errorf("round %s: %q, %v; want %q", round, out.String(), err, want)
		}
	}
	for _, bad := range [][]string{{"-round", "1"}, {"-machine", "pod-1"}, {"-machine", "pod-1", "-round", "11"}, {"-machine", "pod-1", "-round", "0"}} {
		if err := run(append([]string{"scaleorder"}, bad...), &bytes.Buffer{}); err == nil {
			t.Errorf("scaleorder %v gave no error", bad)
		}
	}
}

func TestScaleCommandRound(t *testing.T) {
	p := scaleFixture(t, t.TempDir(), "s26k-aa-1000-4", nil)
	var out bytes.Buffer
	if err := run([]string{"scale", "-prefix", p, "-samples", p + ".csv.gz", "-group", "s26k-aa", "-version", "v1", "-round", "4"}, &out); err != nil {
		t.Fatal(err)
	}
	if !strings.Contains(out.String(), "throttled periods 0,") {
		t.Errorf("output %q", out.String())
	}
	runs, err := readScaleRuns(filepath.Dir(p))
	if err != nil || len(runs) != 1 || runs[0].Round != 4 || runs[0].Group != "s26k-aa" || runs[0].Throttled == nil {
		t.Fatalf("%+v, %v", runs, err)
	}
	if err := run([]string{"scale", "-prefix", p, "-samples", p + ".csv.gz", "-group", "s26k-aa", "-version", "v1", "-round", "11"}, &out); err == nil {
		t.Error("round 11 gave no error")
	}
}

// writeMachine writes a machine's directory: its environment record, a grid
// in which both groups meet the headline condition at 100 to 800 and have
// not run the next rate, 1,200, and a bol.com check whose s1m has gateway CPU k times s26k's and
// p90 p90 ms, with an A/A group equal to s26k but for round 1.
func writeMachine(t *testing.T, root, name, cpu string, k, p90 float64) string {
	t.Helper()
	dir := filepath.Join(root, name)
	var grid []scaleRun
	for _, rate := range []float64{100, 200, 400, 800} {
		grid = append(grid, scaleRuns("s1m", rate, []float64{1, 1, 1}, []float64{10, 10, 10}, 0)...)
		grid = append(grid, scaleRuns("s26k", rate, []float64{1, 1, 1}, []float64{5, 5, 5}, 0)...)
	}
	base := seq(10, 1, 0)
	aa := slices.Clone(base)
	aa[0] = 1.25
	bol := slices.Concat(bolRuns("s1m", seq(10, p90, 0), seq(10, k, 0)), bolRuns("s26k", seq(10, 10, 0), base), bolRuns("s26k-aa", seq(10, 10, 0), aa))
	for sub, runs := range map[string][]scaleRun{"grid": grid, "bol": bol} {
		if err := os.MkdirAll(filepath.Join(dir, sub), 0o755); err != nil {
			t.Fatal(err)
		}
		for _, r := range runs {
			r.Boot = "boot of " + name
			if err := writeJSON(filepath.Join(dir, sub, r.Name+".summary.json"), r); err != nil {
				t.Fatal(err)
			}
		}
	}
	env := "boot: a\ncpu: " + cpu + ", 8 CPUs\n\nboot: b\ncpu: " + cpu + ", 8 CPUs\n\n"
	if err := os.WriteFile(filepath.Join(dir, "env.txt"), []byte(env), 0o644); err != nil {
		t.Fatal(err)
	}
	return dir
}

func TestScalePods(t *testing.T) {
	root := t.TempDir()
	dirs := []string{
		writeMachine(t, root, "pod-1", "CPU A", 2, 40),
		writeMachine(t, root, "pod-2", "CPU B", 3, 60), // p90 60 ms: fails the check
		writeMachine(t, root, "pod-3", "CPU A", 1.5, 40),
	}
	var out bytes.Buffer
	if err := run([]string{"scalepods", "-dir", strings.Join(dirs, ",")}, &out); err != nil {
		t.Fatal(err)
	}
	for _, want := range []string{
		"| pod-1 | CPU A, 8 CPUs | c1 | 24 | 30 |", "| pod-2 | CPU B, 8 CPUs | c1 | 24 | 30 |",
		"| Group | pod-1 | pod-2 | pod-3 |",
		"| s1m | pass | fail | pass |", "| s26k | pass | pass | pass |", "| vg | not judged: 0 runs | not judged: 0 runs | not judged: 0 runs |",
		"| s1m | not decided, next rate 1200 | not decided, next rate 1200 | not decided, next rate 1200 |",
		"pod-2:\n\n| Pair | Figure |",
		"| s1m over s26k | Gateway CPU | 10 | 3.000 | 3.000 to 3.000 | 0.0020 |",
		// The A/A ratios are 1.25 once and 1 nine times: one difference
		// that is not 0, so p is 1; the interval's upper end is 1 unless
		// resamples draw the one value often enough.
		"| s26k-aa over s26k | Gateway CPU | 10 | 1.000 | 1.000 to 1.000 | 1.0000 |",
		"- Gateway CPU: s1m is higher than s26k on all 3 machines: median ratios 2.000, 3.000, 1.500",
		"- Replicas CPU: s1m is higher than s26k on all 3 machines: median ratios 2.000, 3.000, 1.500",
		// p90 is 4 times s26k's on two machines and 6 times on one; the A/A group's is s26k's.
		"- p90: s1m is higher than s26k on all 3 machines: median ratios 4.000, 6.000, 4.000",
	} {
		if !strings.Contains(out.String(), want) {
			t.Errorf("output lacks %q:\n%s", want, out.String())
		}
	}

	// Two machines give no conclusion; a directory without results is a
	// machine with no runs and no CPU.
	out.Reset()
	empty := filepath.Join(root, "pod-9")
	if err := os.Mkdir(empty, 0o755); err != nil {
		t.Fatal(err)
	}
	if err := run([]string{"scalepods", "-dir", dirs[0] + "," + dirs[1]}, &out); err != nil {
		t.Fatal(err)
	}
	if !strings.Contains(out.String(), "- Gateway CPU: no conclusion: 2 machines, fewer than 3") {
		t.Errorf("two machines:\n%s", out.String())
	}
	out.Reset()
	if err := run([]string{"scalepods", "-dir", strings.Join(append(dirs, empty), ",")}, &out); err != nil {
		t.Fatal(err)
	}
	for _, want := range []string{"| pod-9 | missing | missing | 0 | 0 |", "- Gateway CPU: no conclusion: pod-9 compares 0 rounds and its A/A 0, fewer than 8"} {
		if !strings.Contains(out.String(), want) {
			t.Errorf("output lacks %q:\n%s", want, out.String())
		}
	}

	// Runs of another commit on one machine: nothing is concluded.
	other := writeMachine(t, root, "pod-4", "CPU A", 2, 40)
	for _, sub := range []string{"grid", "bol"} {
		runs, err := readScaleRuns(filepath.Join(other, sub))
		if err != nil {
			t.Fatal(err)
		}
		for _, r := range runs {
			r.Commit = "c2"
			if err := writeJSON(filepath.Join(other, sub, r.Name+".summary.json"), r); err != nil {
				t.Fatal(err)
			}
		}
	}
	out.Reset()
	if err := run([]string{"scalepods", "-dir", dirs[0] + "," + dirs[2] + "," + other}, &out); err != nil {
		t.Fatal(err)
	}
	for _, want := range []string{"| pod-4 | CPU A, 8 CPUs | c2 | 24 | 30 |", "- p99: no conclusion: the machines' runs are of 2 commits"} {
		if !strings.Contains(out.String(), want) {
			t.Errorf("output lacks %q:\n%s", want, out.String())
		}
	}
	if strings.Contains(out.String(), "is higher") {
		t.Errorf("a conclusion from two commits:\n%s", out.String())
	}

	// Two machines with runs of one boot ran on one host: nothing is
	// concluded, though each alone would count.
	twin := writeMachine(t, root, "pod-5", "CPU A", 2, 40)
	runs, err := readScaleRuns(filepath.Join(twin, "bol"))
	if err != nil {
		t.Fatal(err)
	}
	runs[0].Boot = "boot of pod-3"
	if err := writeJSON(filepath.Join(twin, "bol", runs[0].Name+".summary.json"), runs[0]); err != nil {
		t.Fatal(err)
	}
	out.Reset()
	if err := run([]string{"scalepods", "-dir", dirs[0] + "," + dirs[2] + "," + twin}, &out); err != nil {
		t.Fatal(err)
	}
	if want := "- p99: no conclusion: pod-3 and pod-5 have runs of one boot, so of one host"; !strings.Contains(out.String(), want) {
		t.Errorf("output lacks %q:\n%s", want, out.String())
	}
	if strings.Contains(out.String(), "is higher") {
		t.Errorf("a conclusion from two machines on one host:\n%s", out.String())
	}

	// The machines' directories must be named, exist and differ.
	for name, d := range map[string]string{"none": "", "an empty name": dirs[0] + ",," + dirs[1], "twice": dirs[0] + "," + dirs[0],
		"missing": dirs[0] + "," + filepath.Join(root, "pod-7"), "a file": dirs[0] + "," + filepath.Join(dirs[1], "env.txt")} {
		if err := run([]string{"scalepods", "-dir", d}, &out); err == nil {
			t.Errorf("%s: -dir %q gave no error", name, d)
		}
	}
}

func TestAANotes(t *testing.T) {
	names := []string{"pod-1", "pod-2", "pod-3", "pod-4", "pod-5"}
	aa := []paired{{N: 10, Lo: 0.95, Hi: 1.05}, {N: 10, Lo: 1.02, Hi: 1.05}, {N: 8, Lo: 0.9, Hi: 0.99}, {}, {N: 10, Lo: 1, Hi: 1}}
	got := aaNotes(names, "p90", aa)
	want := []string{"on pod-2 the A/A interval of p90, 1.020 to 1.050, does not hold 1", "on pod-3 the A/A interval of p90, 0.900 to 0.990, does not hold 1"}
	if !slices.Equal(got, want) {
		t.Errorf("got %q\nwant %q", got, want)
	}
}
