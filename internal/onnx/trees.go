package onnx

import (
	"cmp"
	"errors"
	"fmt"
	"math"
	"math/bits"
	"math/rand/v2"
	"slices"

	"google.golang.org/protobuf/encoding/protowire"
)

// maxLeaves is the most leaves of a tree in trees, one byte's bits, and maxTrees
// the most trees, since left grows with the square of their number.
const maxLeaves, maxTrees = 8, 1000

// trees scores rows as ONNX Runtime runs a TreeEnsembleRegressor, to the bit
// and in a fraction of the time (D210). It is QuickScorer (Lucchese et al.,
// SIGIR 2015) for small trees. A byte per tree has a bit for each leaf, the
// leftmost the lowest, and a condition x <= t that a row fails clears the
// leaves on its left. The lowest bit left over is the leaf that the row falls
// into. A row fails the conditions with the smallest t of each feature, so
// what they leave is worked out beforehand for each number of them, and a
// row takes one search and one AND a feature.
type trees struct {
	at     [][]float32          // each feature's t, ascending, each once
	left   [][][]uint64         // by feature and number of t failed: the bytes of all trees, eight to a word
	leaves [][maxLeaves]float32 // each tree's scores, left to right
	into   []float32            // a row into each leaf that one can fall into
}

// block is how many rows are scored together: the sums of several rows can
// overlap in the CPU, where the additions of one row wait for each other.
const block = 16

// rank returns the score of each row: the sum of its leaves in the order of
// the trees, in float32 as ONNX Runtime adds them.
func (t *trees) rank(features []float32) []float32 {
	nf, words := len(t.at), (len(t.leaves)+7)/8
	out := make([]float32, len(features)/nf)
	reached := make([]uint64, block*words)
	for first := 0; first < len(out); first += block {
		sums := out[first:min(first+block, len(out))]
		for i := range sums {
			row, r := features[(first+i)*nf:(first+i+1)*nf], reached[i*words:(i+1)*words]
			for w := range r {
				r[w] = math.MaxUint64
			}
			for j, x := range row {
				for w, l := range t.left[j][failed(t.at[j], x)][:len(r)] {
					r[w] &= l
				}
			}
		}
		for w := range words {
			leaves := t.leaves[8*w : min(8*w+8, len(t.leaves))]
			for i, sum := range sums {
				r := reached[i*words+w]
				for tree := range leaves {
					sum += leaves[tree][bits.TrailingZeros8(uint8(r))&(maxLeaves-1)]
					r >>= 8
				}
				sums[i] = sum
			}
		}
	}
	return out
}

// edges returns rows for Confirm: first two by two, of each feature a number
// that t compares with, and the next above it. Every such number has its turn,
// beside others of the other features at random. Then a row into each leaf.
func (t *trees) edges() []float32 {
	pairs := 256
	for _, at := range t.at {
		pairs = max(pairs, len(at))
	}
	nf, r := len(t.at), rand.New(rand.NewPCG(0, 0))
	out := make([]float32, 2*pairs*nf)
	for j, at := range t.at {
		var turns []int
		for i := 0; i < pairs && len(at) > 0; i++ {
			if len(turns) == 0 {
				turns = r.Perm(len(at))
			}
			x := at[turns[0]]
			turns = turns[1:]
			out[2*i*nf+j], out[(2*i+1)*nf+j] = x, math.Nextafter32(x, math.MaxFloat32)
		}
	}
	return append(out, t.into...)
}

// failed returns the number of values t in at, ascending, for which x <= t is
// false.
func failed(at []float32, x float32) int {
	lo, hi := 0, len(at)
	for lo < hi {
		if mid := int(uint(lo+hi) / 2); x <= at[mid] {
			hi = mid
		} else {
			lo = mid + 1
		}
	}
	return lo
}

// treeNode is a node of a tree as the operator's attributes list it.
type treeNode struct {
	leaf    bool
	feature int
	at      float32 // a row with x <= at goes to node yes, another to node no
	yes, no int64
	scored  bool    // a leaf whose score is known
	score   float32 // that score
}

// errNotTrees says that a model is not one that trees can run.
var errNotTrees = errors.New("not a sum of at most 1000 trees of at most 8 leaves")

// readTrees returns the trees of a model that is their sum and nothing else,
// as tools/bundle/build.py writes it, and errNotTrees for any other.
func readTrees(model []byte, features int) (*trees, error) {
	a, err := treeAttributes(model)
	if err != nil {
		return nil, err
	}
	type key struct{ tree, node int64 }
	nodes := map[key]treeNode{}
	var roots []key // the first node of each tree
	n := len(a["nodes_treeids"].ints)
	for _, name := range []string{"nodes_nodeids", "nodes_featureids", "nodes_truenodeids", "nodes_falsenodeids"} {
		if len(a[name].ints) != n {
			return nil, errNotTrees
		}
	}
	if len(a["nodes_values"].floats) != n || len(a["nodes_modes"].strings) != n {
		return nil, errNotTrees
	}
	for i, tree := range a["nodes_treeids"].ints {
		mode, feature := a["nodes_modes"].strings[i], a["nodes_featureids"].ints[i]
		if mode != "LEAF" && mode != "BRANCH_LEQ" || feature < 0 || feature >= int64(features) {
			return nil, errNotTrees
		}
		if i == 0 || tree != a["nodes_treeids"].ints[i-1] {
			roots = append(roots, key{tree, a["nodes_nodeids"].ints[i]})
		}
		nodes[key{tree, a["nodes_nodeids"].ints[i]}] = treeNode{
			leaf: mode == "LEAF", feature: int(feature), at: a["nodes_values"].floats[i],
			yes: a["nodes_truenodeids"].ints[i], no: a["nodes_falsenodeids"].ints[i],
		}
	}
	ids := a["target_nodeids"].ints
	if len(roots) > maxTrees || len(a["target_treeids"].ints) != len(ids) || len(a["target_ids"].ints) != len(ids) || len(a["target_weights"].floats) != len(ids) {
		return nil, errNotTrees
	}
	// ONNX Runtime takes the first of two scores of a leaf, and nodes_values for a leaf without one.
	for i, tree := range a["target_treeids"].ints {
		k := key{tree, ids[i]}
		x := nodes[k]
		if !x.leaf || x.scored || a["target_ids"].ints[i] != 0 {
			return nil, errNotTrees
		}
		x.scored, x.score = true, a["target_weights"].floats[i]
		nodes[k] = x
	}

	type condition struct {
		at    float32
		tree  int
		clear uint8 // the leaves on its left
	}
	conditions := make([][]condition, features)
	t := &trees{at: make([][]float32, features), left: make([][][]uint64, features), leaves: make([][maxLeaves]float32, len(roots))}
	for tree, root := range roots {
		leaves := 0
		// A row falls into the node at hand if each feature is above over and at most upTo.
		over, upTo := slices.Repeat([]float32{float32(math.Inf(-1))}, features), slices.Repeat([]float32{float32(math.Inf(1))}, features)
		var walk func(node int64, depth int) error
		walk = func(node int64, depth int) error {
			x, ok := nodes[key{root.tree, node}]
			if !ok || depth == maxLeaves || leaves == maxLeaves || x.leaf != x.scored || !x.leaf && math.IsNaN(float64(x.at)) {
				return errNotTrees
			}
			if x.leaf {
				t.leaves[tree][leaves] = x.score
				leaves++
				t.into = append(t.into, between(over, upTo)...)
				return nil
			}
			first, o, u := leaves, over[x.feature], upTo[x.feature]
			upTo[x.feature] = min(u, x.at)
			if err := walk(x.yes, depth+1); err != nil {
				return err
			}
			conditions[x.feature] = append(conditions[x.feature], condition{x.at, tree, uint8(1<<leaves - 1<<first)})
			over[x.feature], upTo[x.feature] = max(o, x.at), u
			err := walk(x.no, depth+1)
			over[x.feature] = o
			return err
		}
		if err := walk(root.node, 0); err != nil {
			return nil, err
		}
	}
	for j, cs := range conditions {
		slices.SortFunc(cs, func(a, b condition) int { return cmp.Compare(a.at, b.at) })
		left := slices.Repeat([]uint64{math.MaxUint64}, (len(roots)+7)/8)
		t.left[j] = [][]uint64{slices.Clone(left)}
		for i, c := range cs {
			left[c.tree/8] &^= uint64(c.clear) << (8 * (c.tree % 8))
			if i+1 == len(cs) || cs[i+1].at != c.at {
				t.at[j] = append(t.at[j], c.at)
				t.left[j] = append(t.left[j], slices.Clone(left))
			}
		}
	}
	return t, nil
}

// between returns a row whose features are each above over and at most upTo, or
// nil if there is none.
func between(over, upTo []float32) []float32 {
	row := make([]float32, len(over))
	for j, o := range over {
		switch u := upTo[j]; {
		case o >= u:
			return nil
		case !math.IsInf(float64(u), 1):
			row[j] = u
		case !math.IsInf(float64(o), -1):
			row[j] = math.Nextafter32(o, u)
		}
	}
	return row
}

// attribute is the value of a node's attribute in a graph, of whichever kind.
type attribute struct {
	i       int64
	ints    []int64
	floats  []float32
	strings []string
}

// treeAttributes returns the attributes of the TreeEnsembleRegressor of a
// model whose graph holds that and the Squeeze of its output alone.
func treeAttributes(model []byte) (map[string]attribute, error) {
	var ops []string
	attributes := map[string]attribute{}
	// The field numbers are those of onnx.proto.
	err := fields(model, func(model field) error {
		if model.num != 7 { // graph
			return nil
		}
		return fields(model.bytes, func(graph field) error {
			if graph.num != 1 { // node
				return nil
			}
			return fields(graph.bytes, func(node field) error {
				switch node.num {
				case 4: // op_type
					ops = append(ops, string(node.bytes))
				case 5: // attribute
					var name string
					var a attribute
					err := fields(node.bytes, func(f field) error {
						switch f.num {
						case 1:
							name = string(f.bytes)
						case 3:
							a.i = int64(f.value)
						case 7:
							a.floats = append(a.floats, math.Float32frombits(uint32(f.value)))
						case 8:
							a.ints = append(a.ints, int64(f.value))
						case 9:
							a.strings = append(a.strings, string(f.bytes))
						}
						return nil
					})
					attributes[name] = a
					return err
				}
				return nil
			})
		})
	})
	if err != nil {
		return nil, err
	}
	known := []string{
		"n_targets", "nodes_treeids", "nodes_nodeids", "nodes_modes", "nodes_featureids", "nodes_values", "nodes_truenodeids", "nodes_falsenodeids",
		"target_treeids", "target_nodeids", "target_ids", "target_weights",
	}
	for name := range attributes {
		if !slices.Contains(known, name) {
			return nil, errNotTrees
		}
	}
	if !slices.Equal(ops, []string{"TreeEnsembleRegressor", "Squeeze"}) || attributes["n_targets"].i != 1 {
		return nil, errNotTrees
	}
	return attributes, nil
}

// field is a field of a protobuf message: its number and its value, bytes for
// a string or a message.
type field struct {
	num   protowire.Number
	value uint64
	bytes []byte
}

// fields calls f with each field of message.
func fields(message []byte, f func(field) error) error {
	for len(message) > 0 {
		num, typ, n := protowire.ConsumeTag(message)
		if n < 0 {
			return protowire.ParseError(n)
		}
		message = message[n:]
		x := field{num: num}
		switch typ {
		case protowire.VarintType:
			x.value, n = protowire.ConsumeVarint(message)
		case protowire.Fixed32Type:
			var v uint32
			v, n = protowire.ConsumeFixed32(message)
			x.value = uint64(v)
		case protowire.BytesType:
			x.bytes, n = protowire.ConsumeBytes(message)
		default:
			n = protowire.ConsumeFieldValue(num, typ, message)
		}
		if n < 0 {
			return fmt.Errorf("field %d: %w", num, protowire.ParseError(n))
		}
		message = message[n:]
		if err := f(x); err != nil {
			return err
		}
	}
	return nil
}
