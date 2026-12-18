package main

import (
	"fmt"
	"slices"
	"strings"
	"testing"

	"github.com/prometheus/client_golang/prometheus"

	"github.com/sHyanorn/recserve/internal/events"
)

// g14bRuns returns three runs of each group at 100 requests/s, which meet
// the headline condition, at 150, which meet it for live only, and at 200,
// which stop the grid: each group's headline is 100, live's 150. Each
// path's p99 is 10 ms (ingest) or 5 ms (stream) unless edit changes a run.
func g14bRuns(edit func(r *streamRun)) []streamRun {
	var runs []streamRun
	for _, g := range g14bGroups {
		for _, rate := range []float64{100, 150, 200} {
			for n := 1; n <= 3; n++ {
				p99 := 10.0
				switch {
				case rate == 200:
					p99 = 200
				case rate == 150 && g != "live":
					p99 = 60
				}
				b := func(v float64) *upper { u := upper(v); return &u }
				step := 0.1
				r := streamRun{
					runSummary: runSummary{Name: fmt.Sprintf("%g-%s-%d", rate, g, n), Rate: rate, Valid: true, stats: stats{Answers: 100, P99: p99}},
					Group:      g, Boot: "b1", Commit: "c1",
					CPU:         map[string]float64{"gateway": 1 + float64(n)/10, "kafka": 0.2},
					IngestFresh: &freshness{Observed: 10, P50: b(2), P99: b(10), Max: b(20), Total: 30, Accepted: 30},
					ClockStepMS: &step,
				}
				if g == "live" {
					r.CPU["gateway"] -= 1
				}
				if g != "off" {
					r.StreamFresh = &freshness{Observed: 10, P50: b(1), P99: b(5), Max: b(9), Total: 30, Accepted: 30}
				}
				if edit != nil {
					edit(&r)
				}
				runs = append(runs, r)
			}
		}
	}
	return runs
}

func TestG14bReport(t *testing.T) {
	report := func(t *testing.T, edit func(r *streamRun)) string {
		t.Helper()
		var b strings.Builder
		if err := g14bReport(&b, g14bRuns(edit)); err != nil {
			t.Fatal(err)
		}
		return b.String()
	}
	got := report(t, nil)
	for _, want := range []string{
		"Reading 1. Headlines: off 100, scan 100, live 150; live minus scan +50; live minus off +50.",
		"live against scan: gateway CPU live lower, p99 no difference shown.",
		"- live, headline 150, 6 runs read: stream path highest p50 1.000 ms, p99 5.000 ms, max 9.000 ms; p50 ≤ 5 ms and p99 ≤ 25 ms held; ingest path",
		"- off, headline 100, 3 runs read: ingest path highest p50 2.000 ms, p99 10.000 ms, max 20.000 ms; p50 ≤ 10 ms and p99 ≤ 50 ms held.",
		"- Live's headline above scan's: held.",
		"Pass rule, every such run's p99 ≤ 1000 ms on each of its paths: pass.",
	} {
		if !strings.Contains(got, want) {
			t.Errorf("no %q in\n%s", want, got)
		}
	}
	// A run above its group's headline is not read; one at it is; one whose
	// freshness is not valid is listed apart.
	got = report(t, func(r *streamRun) {
		switch r.Name {
		case "150-live-2":
			u := upper(1220.703125)
			r.StreamFresh.P99 = &u
		case "150-scan-1", "100-off-3":
			u := upper(5000)
			r.IngestFresh.P99 = &u
		case "100-scan-2":
			r.FreshProblems = []string{"the stream path observed 29 events, the gateway accepted 30"}
		}
	})
	for _, want := range []string{
		"stream path highest p50 1.000 ms, p99 1220.703 ms, max 9.000 ms; p50 ≤ 5 ms and p99 ≤ 25 ms not held (150-live-2)",
		"Pass rule, every such run's p99 ≤ 1000 ms on each of its paths: fail: 100-off-3 ingest p99 5000.000 ms; 150-live-2 stream p99 1220.703 ms.",
		"whose freshness is not valid: 100-scan-2 (the stream path observed 29 events, the gateway accepted 30).",
		"- scan, headline 100, 2 runs read:",
	} {
		if !strings.Contains(got, want) {
			t.Errorf("no %q in\n%s", want, got)
		}
	}
	// No verdict while a headline is not decided.
	var b strings.Builder
	if err := g14bReport(&b, g14bRuns(nil)[:8]); err != nil {
		t.Fatal(err)
	}
	if want := "Pass rule, every such run's p99 ≤ 1000 ms on each of its paths: not judged: a headline is not decided."; !strings.Contains(b.String(), want) {
		t.Errorf("no %q in\n%s", want, b.String())
	}
	// Runs of two boots are refused.
	runs := g14bRuns(nil)
	runs[4].Boot = "b2"
	if err := g14bReport(&b, runs); err == nil {
		t.Error("runs of two boots read")
	}
}

// R3's pass rule (D075) fails a path that had not caught up, is not judged
// while another run's freshness is not valid or no group has a headline,
// and holds a p99 of exactly 1 s within its bound.
func TestFreshPassRule(t *testing.T) {
	report := func(t *testing.T, runs []streamRun) string {
		t.Helper()
		var b strings.Builder
		if err := g14bReport(&b, runs); err != nil {
			t.Fatal(err)
		}
		return b.String()
	}
	// With every rate's p99 at 200 ms and three runs of each group at 50
	// requests/s, no group has a headline.
	none := g14bRuns(func(r *streamRun) { r.P99 = 200 })
	for _, r := range slices.Clone(none) {
		if r.Rate == 100 {
			r.Name, r.Rate = strings.Replace(r.Name, "100-", "50-", 1), 50
			none = append(none, r)
		}
	}
	const rule = "Pass rule, every such run's p99 ≤ 1000 ms on each of its paths: "
	for name, c := range map[string]struct {
		runs []streamRun
		want []string
	}{
		"a path not caught up fails": {g14bRuns(func(r *streamRun) {
			switch r.Name {
			case "100-off-2":
				r.IngestFresh.Total = 29
				r.FreshProblems = []string{"the ingest path observed 29 events, the gateway accepted 30"}
			case "100-scan-1":
				r.IngestFresh = &freshness{Accepted: 30}
				r.FreshProblems = []string{"the ingest path observed 0 events, the gateway accepted 30"}
			}
		}), []string{
			"- off, headline 100, 3 runs read: ingest path highest p50 2.000 ms, p99 above 1000 ms, max +Inf ms; p50 ≤ 10 ms and p99 ≤ 50 ms not held (100-off-2).",
			rule + "fail: 100-off-2 ingest not caught up (29 of 30 events); 100-scan-1 ingest not caught up (0 of 30 events).",
		}},
		"every run's freshness not valid": {g14bRuns(func(r *streamRun) {
			step := 2.0
			r.ClockStepMS = &step
			r.FreshProblems = []string{"CLOCK_REALTIME minus CLOCK_MONOTONIC moved 2.000 ms"}
		}), []string{
			"- off, headline 100, 0 runs read:",
			rule + "not judged: a run's freshness is not valid.",
			"whose freshness is not valid: 100-off-1 (CLOCK_REALTIME minus CLOCK_MONOTONIC moved 2.000 ms);",
		}},
		"no headline": {none, []string{
			"Reading 1. Headlines: off none, scan none, live none;",
			rule + "not judged: no group has a headline.",
		}},
	} {
		t.Run(name, func(t *testing.T) {
			got := report(t, c.runs)
			for _, want := range c.want {
				if !strings.Contains(got, want) {
					t.Errorf("no %q in\n%s", want, got)
				}
			}
		})
	}
	t.Run("a p99 of exactly 1 s passes", func(t *testing.T) {
		reg := prometheus.NewRegistry()
		h := prometheus.NewHistogram(prometheus.HistogramOpts{Name: "recserve_ingest_freshness_seconds", Buckets: events.FreshnessBuckets})
		reg.MustRegister(h)
		scrape := func() metrics {
			mfs, err := reg.Gather()
			if err != nil {
				t.Fatal(err)
			}
			m := metrics{}
			for _, mf := range mfs {
				m[mf.GetName()] = mf
			}
			return m
		}
		before := scrape()
		for i := range 100 {
			h.Observe(map[bool]float64{true: 1, false: 0.002}[i >= 98])
		}
		_, b := bucketBounds(scrape(), before, "recserve_ingest_freshness_seconds", 0.99)
		if b[0] == nil || float64(*b[0]) != 1000 {
			t.Fatalf("p99 of 98 events at 2 ms and 2 at 1 s read as %s ms, want 1000", showUpper(b[0]))
		}
		got := report(t, g14bRuns(func(r *streamRun) {
			if r.Name == "100-off-1" {
				r.IngestFresh.P99, r.IngestFresh.Max = b[0], b[0]
			}
		}))
		for _, want := range []string{"ingest path highest p50 2.000 ms, p99 1000.000 ms, max 1000.000 ms", rule + "pass."} {
			if !strings.Contains(got, want) {
				t.Errorf("no %q in\n%s", want, got)
			}
		}
	})
}
