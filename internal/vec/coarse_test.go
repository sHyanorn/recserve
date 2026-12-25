package vec

import (
	"math"
	"math/rand/v2"
	"testing"
)

// Next leaves out no row whose Dot reaches the score, for vectors of any
// length and shape, among them those along the query, whose product is the
// largest there is, and with numbers far apart, which a byte hardly tells
// from 0. For ordinary ones it leaves out those well below.
func TestCoarseLeavesOutNoRow(t *testing.T) {
	r := rand.New(rand.NewPCG(209, 1))
	for n := range 2000 {
		dim, rows := 1+r.IntN(300), 1+r.IntN(20)
		spread, sizes := r.IntN(3)*10, 1+r.IntN(40)
		data := make([]float32, 0, (rows+3)*dim)
		q := make([]float32, dim)
		for range rows + 1 {
			size := math.Exp2(float64(r.IntN(sizes) - 20))
			for i := range q {
				q[i] = float32(size * r.NormFloat64() * math.Exp2(-float64(r.IntN(spread+1))))
			}
			data = append(data, q...) // the last row is the query
		}
		for i := range 2 * dim {
			data = append(data, float32(i/dim)*-3*q[i%dim])
		}
		m, err := NewMatrix(dim, data)
		if err != nil {
			t.Fatal(err)
		}
		c := NewCoarse(m)
		cq := c.Query(q)
		for i := range m.Rows() {
			row := m.Row(int32(i))
			got := Dot(q, row)
			if c.Next(cq, got, i, i+1) != i {
				t.Fatalf("case %d, row %d of %d numbers: left out at its own product %g", n, i, dim, got)
			}
			if above := got + 0.05*math.Sqrt(Dot(q, q)*Dot(row, row)); spread == 0 && above > got && c.Next(cq, above, i, i+1) == i {
				t.Fatalf("case %d, row %d of %d numbers: the product %g may be %g", n, i, dim, got, above)
			}
		}
	}
}

// Go and assembly find the same row, up to the largest numbers that Query
// gives, and no row where none reaches the least.
func TestNext(t *testing.T) {
	r := rand.New(rand.NewPCG(209, 2))
	for dim := 16; dim <= 512; dim += 16 {
		const n = 9
		q, rows, sizes := make([]int16, dim), make([]int8, n*dim), make([]rowSize, n)
		for i := range q {
			q[i] = int16(r.IntN(2*math.MaxInt16+1) - math.MaxInt16)
			if dim == 512 {
				q[i] = math.MaxInt16
			}
		}
		for i := range rows {
			rows[i] = int8(r.IntN(255) - 127)
			if i >= (n-1)*dim && dim == 512 {
				rows[i] = math.MaxInt8
			}
		}
		const unit = 0.25
		most := math.Inf(-1)
		for i := range n {
			sizes[i] = rowSize{math.Exp2(float64(r.IntN(5))), float64(r.IntN(1000))}
			var sum float64
			for j, x := range q {
				sum += float64(x) * float64(rows[i*dim+j])
			}
			sum = sum*unit*sizes[i].scale + sizes[i].off
			for name, f := range map[string]func([]int16, []int8, []rowSize, float64, float64) int{"next": next, "nextGo": nextGo} {
				if got := f(q, rows, sizes[:i+1], unit, sum); got > i || sum > most && got != i {
					t.Fatalf("%s, %d numbers: row %d, want %d", name, dim, got, i)
				}
				if got := f(q, rows, sizes[:i+1], unit, max(most, sum)+0.25); got != i+1 {
					t.Fatalf("%s, %d numbers: row %d of %d reaches more than the most", name, dim, got, i+1)
				}
				if got := f(q, rows, sizes[:i+1], math.NaN(), sum); got != 0 {
					t.Fatalf("%s, %d numbers: a row is left out by a bound that is no number", name, dim)
				}
			}
			most = max(most, sum)
		}
	}
}

// Vectors of more columns than an int32 holds products of 16-bit numbers of are
// bounded too, and a query of zeros leaves no row out.
func TestCoarseEnds(t *testing.T) {
	ones := make([]float32, 5000)
	for i := range ones {
		ones[i] = 1
	}
	m, err := NewMatrix(len(ones), ones)
	if err != nil {
		t.Fatal(err)
	}
	c := NewCoarse(m)
	if q := c.Query(ones); c.Next(q, 5000, 0, 1) != 0 || c.Next(q, 5100, 0, 1) != 1 {
		t.Error("5,000 ones with themselves are not about 5,000")
	}
	if q := c.Query(make([]float32, len(ones))); c.Next(q, 0, 0, 1) != 0 {
		t.Error("a query of zeros leaves a row out at score 0")
	}
}
