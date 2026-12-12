package main

import (
	"math"
	"slices"
	"testing"
)

func TestScaleOrder(t *testing.T) {
	seen := map[string]bool{}
	for _, m := range []string{"pod-1", "pod-2", "pod-3"} {
		for round := 1; round <= bolRounds; round++ {
			o := scaleOrder(m, round)
			if got := slices.Sorted(slices.Values(o)); !slices.Equal(got, slices.Sorted(slices.Values(scaleGroups))) {
				t.Fatalf("%s round %d: %v is not a permutation of the groups", m, round, o)
			}
			if !slices.Equal(o, scaleOrder(m, round)) {
				t.Fatalf("%s round %d: the order changes between calls", m, round)
			}
			seen[m+" "+o[0]] = true
		}
	}
	// 30 draws of the first group from 5: every machine starts some round
	// with more than one group, or the round does not reach the generator.
	for _, m := range []string{"pod-1", "pod-2", "pod-3"} {
		n := 0
		for _, g := range scaleGroups {
			if seen[m+" "+g] {
				n++
			}
		}
		if n < 2 {
			t.Errorf("%s: every round starts with the same group", m)
		}
	}
	if slices.Equal(scaleOrder("pod-1", 1), scaleOrder("pod-2", 1)) && slices.Equal(scaleOrder("pod-1", 2), scaleOrder("pod-2", 2)) && slices.Equal(scaleOrder("pod-1", 3), scaleOrder("pod-2", 3)) {
		t.Error("two machines have the same orders: the name does not reach the generator")
	}
}

func TestRatios(t *testing.T) {
	a := map[int]float64{1: 2, 2: 9, 3: 4, 5: 1}
	b := map[int]float64{1: 1, 2: 3, 3: 0, 4: 7}
	// Round 3 has a 0 in b, round 4 is not in a and round 5 not in b.
	if got := ratios(a, b); !slices.Equal(got, []float64{2, 3}) {
		t.Fatalf("ratios %v, want [2 3]", got)
	}
}

// TestSignedRank checks the exact two-sided p against known answers: the
// first three are scipy.stats.wilcoxon's (1.18.1, method "exact"), and the
// one with zeros and ties, where scipy's exact method ignores the ties, is
// counted over the 128 assignments of signs to the ranks 2, 2, 2, 4, 6, 6
// and 6: 30 are at least as far from 14 as the 22 seen.
func TestSignedRank(t *testing.T) {
	for name, c := range map[string]struct {
		d    []float64
		want float64
	}{
		"all positive": {[]float64{1, 2, 3, 4, 5, 6, 7, 8, 9, 10}, 2.0 / 1024},
		"mixed":        {[]float64{0.5, -1.2, 2.3, 3.1, -0.4, 1.7, 2.9, -0.8, 4.2, 1.1}, 0.064453125},
		"balanced":     {[]float64{1, -2, 3, -4}, 0.875},
		"ties":         {[]float64{0, 1, 1, -2, 3, 3, 3, -1}, 30.0 / 128},
		// The tied pair shares rank 1.5: the positive ranks sum to 6 of 10,
		// and 12 of the 16 assignments are as far from 5. With rank 1
		// each, every assignment would be.
		"tied pair": {[]float64{1, 1, 2, -3}, 0.75},
	} {
		p, ok := signedRank(c.d)
		if !ok || math.Abs(p-c.want) > 1e-12 {
			t.Errorf("%s: p %v, ok %v, want %v", name, p, ok, c.want)
		}
		// The test is two-sided: the mirrored differences give the same p.
		neg := make([]float64, len(c.d))
		for i, v := range c.d {
			neg[i] = -v
		}
		if q, _ := signedRank(neg); q != p {
			t.Errorf("%s: p %v, mirrored %v", name, p, q)
		}
	}
	if _, ok := signedRank([]float64{0, 0}); ok {
		t.Error("differences all 0 gave a p")
	}
}

func TestIntervalRanks(t *testing.T) {
	for n, want := range map[int][2]int{10000: {250, 9749}, 1000: {25, 974}, 40: {1, 38}, 1: {0, 0}} {
		if lo, hi := intervalRanks(n); lo != want[0] || hi != want[1] {
			t.Errorf("%d values: ranks %d and %d, want %v", n, lo, hi, want)
		}
	}
}

func TestBootstrapMedian(t *testing.T) {
	if lo, hi := bootstrapMedian([]float64{3, 3, 3, 3}, 1000, 1); lo != 3 || hi != 3 {
		t.Fatalf("constant values: [%v, %v]", lo, hi)
	}
	// Of three values a resample's median is the smallest with probability
	// 7/27 and the largest with 7/27, so the 2.5% and 97.5% ranks are those.
	if lo, hi := bootstrapMedian([]float64{5, 1, 9}, 10000, 1); lo != 1 || hi != 9 {
		t.Fatalf("three values: [%v, %v], want [1, 9]", lo, hi)
	}
	// Of 1 to 99 the resampled medians stay near 50: their standard
	// deviation is about 1.25 times 28.6/√99, 3.6, so the interval's ends
	// are near 43 and 57.
	vs := make([]float64, 99)
	for i := range vs {
		vs[i] = float64(i + 1)
	}
	lo, hi := bootstrapMedian(vs, 10000, 1)
	if lo < 38 || lo > 46 || hi < 54 || hi > 62 {
		t.Fatalf("1 to 99: [%v, %v], want about [43, 57]", lo, hi)
	}
}

func TestDescribePaired(t *testing.T) {
	// Ten ratios, all above 1: the median of the sorted is the mean of the
	// 5th and 6th, the interval holds it and stays above 1, and p is the
	// smallest ten pairs can give, 2/1024.
	rs := []float64{1.30, 1.10, 1.25, 1.20, 1.15, 1.35, 1.05, 1.40, 1.45, 1.50}
	d := describePaired(rs)
	if d.N != 10 || math.Abs(d.Median-1.275) > 1e-12 || d.P == nil || *d.P != 2.0/1024 {
		t.Fatalf("%+v", d)
	}
	if d.Lo > d.Median || d.Hi < d.Median || d.Lo <= 1 || d.Lo < 1.05 || d.Hi > 1.50 {
		t.Fatalf("interval [%v, %v] around %v", d.Lo, d.Hi, d.Median)
	}
	// Every ratio 1: no test, and an interval of width 0.
	if d := describePaired([]float64{1, 1, 1}); d.P != nil || d.Lo != 1 || d.Hi != 1 || d.Median != 1 {
		t.Fatalf("ratios all 1: %+v", d)
	}
}
