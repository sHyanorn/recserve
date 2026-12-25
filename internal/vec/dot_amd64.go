package vec

import "golang.org/x/sys/cpu"

var useAVX2 = cpu.X86.HasAVX2 && cpu.X86.HasFMA

// dotAVX2 is dotGo in AVX2 and FMA; len(b) == len(a).
//
//go:noescape
func dotAVX2(a, b []float32) float64

// dot32AVX2 is dot32Go in AVX; len(b) == len(a).
//
//go:noescape
func dot32AVX2(a, b []float32) float32

// nextAVX2 is nextGo in AVX2; len(q) is a multiple of 16 above 0, and rows
// holds as many rows as sizes.
//
//go:noescape
func nextAVX2(q []int16, rows []int8, sizes []rowSize, unit, least float64) int
