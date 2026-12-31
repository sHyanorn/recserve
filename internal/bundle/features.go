package bundle

import (
	"math"
	"slices"
	"time"

	"github.com/sHyanorn/recserve/internal/vec"
)

// The sizes of the retrieval sources that the ranker features depend on
// (docs/SPEC.md §8).
const (
	CoocSeeds  = 10                                           // latest history entries used as co-occurrence seeds
	PopularTop = 100                                          // most popular items retrieved
	RecentSpan = int64(3 * 24 * time.Hour / time.Millisecond) // the span before a request that recent_count counts, in ms
	HalfLife   = 120 * 24 * time.Hour / time.Millisecond      // the age at which a line of a history counts half in partner_sum, in ms (D283)
)

// CoocHits returns the co-occurrence candidates of hist, oldest first, from
// the bundle's table (CoocHitsOf).
func (b *Bundle) CoocHits(hist []int32) []vec.Hit {
	return CoocHitsOf(hist, b.CoocRow)
}

// CoocHitsOf returns the co-occurrence candidates of hist, oldest first,
// given each item's co-occurring items with their counts: an item counted c
// times beside the seed s entries from the latest adds c / √(s + 1) to its
// sum over the seeds, and scores ln(1 + the sum) (D150).
func CoocHitsOf(hist []int32, row func(id int32) []vec.Hit) []vec.Hit {
	sums := coocSums(hist, row, func([]vec.Hit) float64 { return 1 })
	out := make([]vec.Hit, 0, len(sums))
	for id, sum := range sums {
		out = append(out, vec.Hit{ID: id, Score: math.Log1p(sum)})
	}
	return out
}

// coocSums returns each item's sum over the seeds of hist, s entries from the
// latest, of its count in the seed's row / the row's unit / √(s + 1).
func coocSums(hist []int32, row func(id int32) []vec.Hit, unit func([]vec.Hit) float64) map[int32]float64 {
	sums := map[int32]float64{}
	for s, id := range latest(hist) {
		hits := row(id)
		u := unit(hits)
		for _, h := range hits {
			sums[h.ID] += h.Score / u / math.Sqrt(float64(s+1))
		}
	}
	return sums
}

// latest returns the CoocSeeds latest entries of hist, the latest first.
func latest(hist []int32) []int32 {
	out := slices.Clone(hist[max(0, len(hist)-CoocSeeds):])
	slices.Reverse(out)
	return out
}

// total is the sum of a co-occurrence row's counts.
func total(row []vec.Hit) (sum float64) {
	for _, h := range row {
		sum += h.Score
	}
	return sum
}

// PopularHits returns the PopularTop most popular items of the bundle's
// list (PopularHitsOf).
func (b *Bundle) PopularHits() []vec.Hit {
	return PopularHitsOf(b.Popular, PopularTop)
}

// PopularHitsOf returns the first n items of popular, best first, the one at
// rank r scoring 1 / (r + 1).
func PopularHitsOf(popular []int32, n int) []vec.Hit {
	pop := popular[:min(n, len(popular))]
	out := make([]vec.Hit, len(pop))
	for r, id := range pop {
		out[r] = vec.Hit{ID: id, Score: 1 / float64(r+1)}
	}
	return out
}

// BestScores returns each ID's highest score among hits.
func BestScores(hits []vec.Hit) map[int32]float64 {
	out := make(map[int32]float64, len(hits))
	for _, h := range hits {
		if s, ok := out[h.ID]; !ok || h.Score > s {
			out[h.ID] = h.Score
		}
	}
	return out
}

// Recency is what a request's RecencyFeatures read from the stream state at
// its time TS (D060, D160): an item's co-occurrence row, its events in the
// window before TS and in the RecentSpan before TS, and the time of its first
// event before TS, false if it has none; and what PartnerSum reads beside the
// table, the time of each entry of the history, nil where they are not known.
type Recency struct {
	TS     int64
	Times  []int64
	Row    func(id int32) []vec.Hit
	Count  func(id int32) int
	Recent func(id int32) int
	First  func(id int32) (int64, bool)
}

// ageUnit is item_age's unit, a day in milliseconds; a test changes it to
// show that golden cases catch another unit.
var ageUnit = float64(24 * time.Hour / time.Millisecond)

// Features returns the ranker's input for cands, one row per candidate,
// the columns of the bundle's ranker_features: RankerFeatures (docs/SPEC.md
// §8), then RecencyFeatures if the bundle's ranker takes them, which rec
// must then give, and PartnerSum if the bundle has a table of partners. hist
// is the history, oldest first, uv the user vector or nil, and cooc and
// popular hold each candidate's best score from those sources (BestScores),
// empty for a source that was skipped. Each value is computed in float64 and
// rounded to float32.
func (b *Bundle) Features(cands, hist []int32, uv []float32, cooc, popular map[int32]float64, rec *Recency) []float32 {
	return b.features(cands, hist, uv, cooc, popular, rec, b.featureCount())
}

// features returns the first nf columns of Features.
func (b *Bundle) features(cands, hist []int32, uv []float32, cooc, popular map[int32]float64, rec *Recency, nf int) []float32 {
	seeds := latest(hist)
	norms := make([]float64, len(seeds))
	for s, id := range seeds {
		norms[s] = math.Sqrt(vec.Dot(b.Vectors.Row(id), b.Vectors.Row(id)))
	}
	histLen := math.Log1p(float64(len(hist)))
	recency := nf > len(RankerFeatures)
	var shares map[int32]float64
	if recency {
		shares = coocSums(hist, rec.Row, total)
	} else {
		seeds = seeds[:min(1, len(seeds))]
	}
	var partners map[int32]float64
	if b.Partners != nil && nf == b.featureCount() {
		partners = b.partnerSums(cands, hist, rec.Times, rec.TS)
	}
	var weights map[int32]float64
	if b.Likely != nil {
		weights = lineWeights(hist, rec.Times, rec.TS)
	}
	out := make([]float32, len(cands)*nf)
	for i, id := range cands {
		row := b.Vectors.Row(id)
		norm := math.Sqrt(vec.Dot(row, row))
		var vs, last, nearest float64
		if uv != nil {
			vs = vec.Dot(uv, row)
		}
		for s, seed := range seeds {
			var cos float64
			if norm > 0 && norms[s] > 0 {
				cos = vec.Dot(row, b.Vectors.Row(seed)) / (norm * norms[s])
			}
			if s == 0 {
				last, nearest = cos, cos
			}
			nearest = max(nearest, cos)
		}
		f := out[i*nf : (i+1)*nf]
		f[0], f[1], f[2] = float32(vs), float32(cooc[id]), float32(popular[id])
		f[3], f[4], f[5] = float32(norm), float32(last), float32(histLen)
		if recency {
			var age float64
			if first, ok := rec.First(id); ok {
				age = math.Log1p(float64(rec.TS-first) / ageUnit)
			}
			f[6], f[7] = float32(math.Log1p(float64(rec.Count(id)))), float32(age)
			f[8], f[9], f[10] = float32(math.Log1p(100*shares[id])), float32(nearest), float32(math.Log1p(float64(rec.Recent(id))))
		}
		if partners != nil {
			f[slices.Index(b.RankerFeatures, PartnerSum)] = float32(math.Log1p(partners[id]))
		}
		if weights != nil {
			sum, width := 0., len(b.Likely)/(b.ItemCount+1)
			for _, p := range b.Likely[int(id)*width : (int(id)+1)*width] {
				sum += weights[p.ID] * float64(p.Weight)
			}
			f[nf-1] = float32(math.Log1p(sum))
		}
	}
	return out
}

// lineWeights returns for each item of hist how much its lines count, by their
// age as in partnerSums.
func lineWeights(hist []int32, times []int64, ts int64) map[int32]float64 {
	out := make(map[int32]float64, len(hist))
	for n, line := range hist {
		counts := 1.
		if times != nil {
			counts = math.Exp2(-float64(max(0, ts-times[n])) / float64(HalfLife))
		}
		out[line] += counts
	}
	return out
}

// LikelyHits returns the most items that are likest to hist and not in seen,
// the likest first.
func (b *Bundle) LikelyHits(hist []int32, times []int64, ts int64, seen map[int32]bool, most int) []vec.Hit {
	sums := map[int32]float64{}
	for line, counts := range lineWeights(hist, times, ts) {
		for _, p := range b.likelyOf[line] {
			sums[p.ID] += counts * float64(p.Weight)
		}
	}
	top := vec.NewTop(most)
	for id, sum := range sums {
		if !seen[id] {
			top.Push(vec.Hit{ID: id, Score: sum})
		}
	}
	return top.Hits()
}

// partnerSums returns for each of ids the sum, over the entries of hist, of
// what the entry's row of the table of partners weighs it. An entry at one of
// times counts half for every HalfLife between it and ts, and in full if it is
// not before ts or, with times nil, always.
func (b *Bundle) partnerSums(ids, hist []int32, times []int64, ts int64) map[int32]float64 {
	sums := make(map[int32]float64, len(ids))
	for _, id := range ids {
		sums[id] = 0
	}
	width := len(b.Partners) / (b.ItemCount + 1)
	for n, line := range hist {
		counts := 1.
		if times != nil {
			counts = math.Exp2(-float64(max(0, ts-times[n])) / float64(HalfLife))
		}
		for _, p := range b.Partners[int(line)*width : (int(line)+1)*width] {
			if sum, asked := sums[p.ID]; asked {
				sums[p.ID] = sum + counts*float64(p.Weight)
			}
		}
	}
	return sums
}

// OwnHits returns the items of hist, each once, scored by own.npy on the
// scale of the ranker's scores, so that of two items, own or not, the one
// with the higher score is the likelier to be bought (D191). It weighs the
// ranker's features but for PartnerSum (D283). The arguments are those of
// Features.
func (b *Bundle) OwnHits(hist []int32, uv []float32, cooc, popular map[int32]float64, rec *Recency) []vec.Hit {
	events := map[int32]int{}
	var ids []int32
	for _, id := range hist {
		if events[id]++; events[id] == 1 {
			ids = append(ids, id)
		}
	}
	nf := b.ownFeatures()
	features := b.features(ids, hist, uv, cooc, popular, rec, nf)
	bias := float64(b.Own[len(b.Own)-1])
	out := make([]vec.Hit, len(ids))
	for i, id := range ids {
		score := float64(b.Own[nf])*math.Log1p(float64(events[id])) + bias
		if b.Again != nil {
			score += float64(b.Own[nf+1]) * float64(b.Again[id])
		}
		for j, x := range features[i*nf : (i+1)*nf] {
			score += float64(b.Own[j]) * float64(x)
		}
		out[i] = vec.Hit{ID: id, Score: score}
	}
	return out
}
