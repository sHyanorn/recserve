package vec

import "math"

// Coarse is a matrix in a byte a number, which finds the rows whose inner
// product with a query may reach a score in a fraction of the time of Dot
// (D211).
type Coarse struct {
	dim    int // the columns, 0 added up to a multiple of 16
	rows   []int8
	sizes  []rowSize
	finest float64 // the largest number that Query gives
}

// rowSize is what a bound takes of a row r, which rows holds as r', r being
// about scale times r': the product of a query of length 1 with r is at most
// off above that with scale times r'.
type rowSize struct{ scale, off float64 }

// CoarseQuery is a query of length norm as its Coarse takes it, q being about
// norm * unit times the whole numbers.
type CoarseQuery struct {
	q          []int16
	unit, norm float64
}

// NewCoarse returns m as a Coarse.
func NewCoarse(m Matrix) *Coarse {
	c := &Coarse{dim: (m.Dim + 15) &^ 15, sizes: make([]rowSize, m.Rows())}
	// No sum of products leaves an int32.
	c.finest = min(math.MaxInt16, math.Floor(math.MaxInt32/math.MaxInt8/float64(c.dim)))
	c.rows = make([]int8, m.Rows()*c.dim)
	for i := range c.sizes {
		r := m.Row(int32(i))
		scale, norm, off := round(r, math.MaxInt8, c.rows[i*c.dim:])
		// With q' and r' the rounded vectors, q·r - q'·r' is
		// q·(r - r') + (q - q')·r', at most |q||r - r'| + |q - q'||r'| by
		// Cauchy-Schwarz. Rounding takes at most half a unit from each
		// number of q, whose largest is finest units, so |q - q'| is at
		// most |q| √dim / 2 finest. 1e-9 outweighs what float64 rounds here,
		// in Next and in Dot, at most dim * 2^-52 of the product of the
		// lengths.
		c.sizes[i] = rowSize{scale, off + (math.Sqrt(float64(c.dim))/2/c.finest+1e-9)*(norm+off)}
	}
	return c
}

// Query returns q for Next.
func (c *Coarse) Query(q []float32) CoarseQuery {
	x := CoarseQuery{q: make([]int16, c.dim)}
	scale, norm, _ := round(q, c.finest, x.q)
	x.unit, x.norm = scale/norm, norm
	return x
}

// Next returns the first row from i on and before end whose Dot with q may be
// score or more, or end if there is none.
func (c *Coarse) Next(q CoarseQuery, score float64, i, end int) int {
	if q.norm == 0 {
		return i // each product is 0
	}
	return i + next(q.q, c.rows[i*c.dim:end*c.dim], c.sizes[i:end], q.unit, score/q.norm)
}

// round writes v / scale, rounded, to out, the largest as most, and returns
// scale, the length of v and that of what the rounding took.
func round[T int8 | int16](v []float32, most float64, out []T) (scale, norm, off float64) {
	for _, x := range v {
		scale = max(scale, math.Abs(float64(x))/most)
	}
	if scale == 0 {
		return 0, 0, 0
	}
	for i, x := range v {
		n := math.Round(float64(x) / scale)
		out[i] = T(n)
		d := float64(x) - n*scale
		off += d * d
	}
	return scale, math.Sqrt(Dot(v, v)), math.Sqrt(off)
}

// next returns the number of rows, len(q) numbers each, before the first
// whose inner product with q, times unit and the row's scale, and with its off
// added, is not below least. len(q) is a multiple of 16.
func next(q []int16, rows []int8, sizes []rowSize, unit, least float64) int {
	if useAVX2 {
		return nextAVX2(q, rows, sizes, unit, least)
	}
	return nextGo(q, rows, sizes, unit, least)
}

func nextGo(q []int16, rows []int8, sizes []rowSize, unit, least float64) int {
	for i, s := range sizes {
		var sum int32
		for j, x := range rows[i*len(q) : (i+1)*len(q)] {
			sum += int32(q[j]) * int32(x)
		}
		if !(float64(sum)*unit*s.scale+s.off < least) {
			return i
		}
	}
	return len(sizes)
}
