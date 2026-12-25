package bundle

import (
	"fmt"
	"math"
	"math/rand/v2"
	"slices"
	"testing"
)

// partners is the table that docs/DECISIONS.md D252 tries: for each item the
// others that customers buy with it over their whole histories, width to a
// row, 0-padded, and what each of them weighs. The product has no such table.
type partners struct {
	width   int
	ids     []int32
	weights []float32
}

// sums gives each of ids ln(1 + what the rows of every line of hist weigh it).
// place holds a 0 for each item, and does again at the end.
func (p partners) sums(hist, ids, place []int32) []float32 {
	total := make([]float64, len(ids)+1)
	for k, id := range ids {
		place[id] = int32(k + 1)
	}
	for _, line := range hist {
		at := int(line) * p.width
		weights := p.weights[at : at+p.width]
		for j, id := range p.ids[at : at+p.width] {
			total[place[id]] += float64(weights[j]) // place 0 takes those that are not asked for
		}
	}
	out := make([]float32, len(ids))
	for k, id := range ids {
		place[id] = 0
		out[k] = float32(math.Log1p(total[k+1]))
	}
	return out
}

func somePartners(r *rand.Rand, items, width int) partners {
	p := partners{width, make([]int32, (items+1)*width), make([]float32, (items+1)*width)}
	for at := width; at < len(p.ids); at++ {
		p.ids[at], p.weights[at] = int32(1+r.IntN(items)), r.Float32()*100
	}
	return p
}

func someItems(r *rand.Rand, items, n int) []int32 {
	out := make([]int32, n)
	for i, id := range r.Perm(items)[:n] {
		out[i] = int32(id + 1)
	}
	return out
}

func TestPartnersSumsAreThoseOfAPlainLoop(t *testing.T) {
	r := rand.New(rand.NewPCG(3, 4))
	const items = 300
	p, place := somePartners(r, items, 20), make([]int32, items+1)
	for range 50 {
		hist, ids := make([]int32, r.IntN(40)), someItems(r, items, 100)
		for i := range hist {
			hist[i] = int32(1 + r.IntN(items)) // an item may stand in it twice
		}
		got := p.sums(hist, ids, place)
		for k, id := range ids {
			var want float64
			for _, line := range hist {
				for j := range p.width {
					if at := int(line)*p.width + j; p.ids[at] == id {
						want += float64(p.weights[at])
					}
				}
			}
			if math.Abs(float64(got[k])-math.Log1p(want)) > 1e-5 {
				t.Fatalf("item %d: %v, want %v", id, got[k], math.Log1p(want))
			}
		}
		if slices.Max(place) != 0 {
			t.Fatal("place is not 0 again")
		}
	}
}

// BenchmarkPartners times sums for the 512 candidates of a request and as
// many of the customer's own items as the history has lines: the median
// history of a supermarket's customers, 60 lines, and the longest that a
// gateway reads. Each request has other items, so that the caches do not hold
// its rows.
func BenchmarkPartners(b *testing.B) {
	for _, items := range []int{25_612, 1_000_000} {
		for _, width := range []int{50, 200} {
			if items*width > 100_000_000 {
				continue // 1.6 GB
			}
			r := rand.New(rand.NewPCG(1, 2))
			p, place := somePartners(r, items, width), make([]int32, items+1)
			for _, lines := range []int{60, 500} {
				hists, ids := make([][]int32, 200), make([][]int32, 200)
				for q := range hists {
					hists[q] = someItems(r, items, lines)
					ids[q] = append(someItems(r, items, 512), hists[q]...)
				}
				b.Run(fmt.Sprintf("%d-items/%d-partners/%d-lines", items, width, lines), func(b *testing.B) {
					b.ReportAllocs()
					for q := 0; b.Loop(); q++ {
						p.sums(hists[q%200], ids[q%200], place)
					}
				})
			}
		}
	}
}
