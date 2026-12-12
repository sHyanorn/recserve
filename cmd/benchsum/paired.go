package main

import (
	"hash/fnv"
	"math"
	"math/rand/v2"
	"slices"
)

// The scale stage on rented machines (docs/BENCHMARK_PROTOCOL.md, Scale,
// amendment of 2026-12-12): at 1,000 requests/s the groups run in rounds,
// and two groups are compared by the ratio of their figures in each round.

// bolRounds is the number of rounds of the bol.com check.
const bolRounds = 10

// scaleOrder is the order of scaleGroups in a round on a machine: a
// permutation drawn by a PCG seeded with the FNV-1a hash of the machine's
// name and with the round, so the orders are fixed once the machines are
// named.
func scaleOrder(machine string, round int) []string {
	h := fnv.New64a()
	h.Write([]byte(machine))
	rng := rand.New(rand.NewPCG(h.Sum64(), uint64(round)))
	out := make([]string, len(scaleGroups))
	for i, j := range rng.Perm(len(scaleGroups)) {
		out[i] = scaleGroups[j]
	}
	return out
}

// paired describes the ratios of two groups' figures over the rounds that
// both have.
type paired struct {
	N      int      // rounds
	Median float64  // of the ratios
	Lo, Hi float64  // the median's bootstrap 95% interval
	P      *float64 // Wilcoxon's signed-rank test of the ratios' logarithms against 0, exact, two-sided; nil if every ratio is 1
}

// pairedResamples and pairedSeed are the bootstrap's.
const (
	pairedResamples = 10000
	pairedSeed      = 1
)

// ratios returns a's figure over b's for each round both have, in round
// order; a round whose figure in b is 0 has no ratio.
func ratios(a, b map[int]float64) []float64 {
	var rounds []int
	for k := range a {
		if v, ok := b[k]; ok && v != 0 {
			rounds = append(rounds, k)
		}
	}
	slices.Sort(rounds)
	out := make([]float64, len(rounds))
	for i, k := range rounds {
		out[i] = a[k] / b[k]
	}
	return out
}

// describePaired describes ratios, at least one.
func describePaired(rs []float64) paired {
	sorted := slices.Sorted(slices.Values(rs))
	out := paired{N: len(rs), Median: median(sorted)}
	out.Lo, out.Hi = bootstrapMedian(rs, pairedResamples, pairedSeed)
	logs := make([]float64, len(rs))
	for i, r := range rs {
		logs[i] = math.Log(r)
	}
	if v, ok := signedRank(logs); ok {
		out.P = &v
	}
	return out
}

// bootstrapMedian returns the 95% interval of the median of vs from
// resamples of vs, drawn with replacement by a PCG seeded with seed: the
// resampled medians at intervalRanks, as the recall test's bootstrap takes
// them.
func bootstrapMedian(vs []float64, resamples int, seed uint64) (lo, hi float64) {
	rng := rand.New(rand.NewPCG(seed, 0))
	medians := make([]float64, resamples)
	draw := make([]float64, len(vs))
	for b := range resamples {
		for i := range draw {
			draw[i] = vs[rng.IntN(len(vs))]
		}
		slices.Sort(draw)
		medians[b] = median(draw)
	}
	slices.Sort(medians)
	i, j := intervalRanks(resamples)
	return medians[i], medians[j]
}

// intervalRanks returns the ranks, from 0, of a 95% interval's ends among n
// sorted values: ⌊0.025 n⌋ and ⌈0.975 n⌉ − 1.
func intervalRanks(n int) (lo, hi int) {
	return int(math.Floor(0.025 * float64(n))), int(math.Ceil(0.975*float64(n))) - 1
}

// signedRank is Wilcoxon's signed-rank test that the differences d are
// symmetric about 0: zeros are dropped, the absolute values ranked with
// tied values sharing their mean rank, and the exact two-sided p is the
// share of the 2^n assignments of signs whose sum of positive ranks is at
// least as far from its mean as the one seen. ok is false if every
// difference is 0.
func signedRank(d []float64) (p float64, ok bool) {
	var abs []float64
	for _, v := range d {
		if v != 0 {
			abs = append(abs, math.Abs(v))
		}
	}
	n := len(abs)
	if n == 0 {
		return 0, false
	}
	sorted := slices.Sorted(slices.Values(abs))
	// rank2 is twice a value's rank, an integer also for a tie's mean rank:
	// the values equal to it hold ranks first+1 to last+1.
	rank2 := func(v float64) int {
		first, _ := slices.BinarySearch(sorted, v)
		last := first
		for last+1 < n && sorted[last+1] == v {
			last++
		}
		return first + last + 2
	}
	total, seen := 0, 0
	ranks := make([]int, 0, n)
	for _, v := range d {
		if v == 0 {
			continue
		}
		r := rank2(math.Abs(v))
		ranks = append(ranks, r)
		total += r
		if v > 0 {
			seen += r
		}
	}
	// counts[s] is the number of sign assignments whose positive ranks sum
	// to s/2.
	counts := make([]float64, total+1)
	counts[0] = 1
	for _, r := range ranks {
		for s := total; s >= r; s-- {
			counts[s] += counts[s-r]
		}
	}
	far := func(s int) int { return max(2*s-total, total-2*s) }
	var extreme float64
	for s, c := range counts {
		if far(s) >= far(seen) {
			extreme += c
		}
	}
	return extreme / math.Pow(2, float64(n)), true
}
