package fresh

import (
	"iter"
	"slices"
)

// chunkLen bounds the elements of a series' chunk.
const chunkLen = 512

// series is a list by time, the elements of one time in the order they came.
// It is cut into chunks, none of them empty, so that an element that comes late
// moves those of one chunk, however long the list is (D113).
type series [][]stamped

func stampedTS(x stamped) int64 { return x.ts }

// at returns the place of the first element not before t, its chunk and its
// index there: len(s) and 0 without one.
func (s series) at(t int64) (c, i int) {
	c = before(s, t, func(chunk []stamped) int64 { return chunk[len(chunk)-1].ts })
	if c < len(s) {
		i = before(s[c], t, stampedTS)
	}
	return c, i
}

// before returns the number of elements before t.
func (s series) before(t int64) int {
	c, n := s.at(t)
	for _, chunk := range s[:c] {
		n += len(chunk)
	}
	return n
}

// between gives the elements in [from, to).
func (s series) between(from, to int64) iter.Seq[stamped] {
	return func(yield func(stamped) bool) {
		for c, i := s.at(from); c < len(s); c, i = c+1, 0 {
			for _, x := range s[c][i:] {
				if x.ts >= to || !yield(x) {
					return
				}
			}
		}
	}
}

// insert puts x behind the elements of its time and before.
func (s series) insert(x stamped) series {
	c, i := s.at(x.ts + 1)
	if c == len(s) { // the newest: behind the last, in a chunk of its own if that is full
		if c == 0 || len(s[c-1]) == chunkLen {
			return append(s, []stamped{x})
		}
		s[c-1] = append(s[c-1], x)
		return s
	}
	if len(s[c]) == chunkLen {
		const half = chunkLen / 2
		s = slices.Insert(s, c+1, slices.Clone(s[c][half:]))
		s[c] = s[c][:half]
		if i > half {
			c, i = c+1, i-half
		}
	}
	s[c] = slices.Insert(s[c], i, x)
	return s
}

// remove takes x out of s, which must hold it.
func (s series) remove(x stamped) series {
	c, i := s.at(x.ts)
	for s[c][i] != x {
		if i++; i == len(s[c]) {
			c, i = c+1, 0
		}
	}
	if s[c] = slices.Delete(s[c], i, i+1); len(s[c]) == 0 {
		return slices.Delete(s, c, c+1)
	}
	return s
}

// since returns s without the elements before t, which it lets go.
func (s series) since(t int64) series {
	c, i := s.at(t)
	if c == 0 && i == 0 {
		return s
	}
	s = slices.Clone(s[c:])
	if i > 0 {
		s[0] = slices.Clone(s[0][i:])
	}
	return s
}
