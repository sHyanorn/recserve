//go:build !amd64

package vec

const useAVX2 = false

func dotAVX2(a, b []float32) float64 { return dotGo(a, b) }

func dot32AVX2(a, b []float32) float32 { return dot32Go(a, b) }

func nextAVX2(q []int16, rows []int8, sizes []rowSize, unit, least float64) int {
	return nextGo(q, rows, sizes, unit, least)
}
