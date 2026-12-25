package onnx

import (
	"context"
	"errors"
	"math"
	"math/rand/v2"
	"testing"

	"google.golang.org/protobuf/encoding/protowire"

	"github.com/sHyanorn/recserve/internal/onnx/onnxtest"
)

// ensemble is a TreeEnsembleRegressor being written.
type ensemble struct {
	treeIDs, nodeIDs, featureIDs, yes, no []int64
	at                                    []float32
	modes                                 []string
	leafTrees, leafIDs, leafTargets       []int64
	scores                                []float32
	targets                               int64
}

// grow adds a tree of the given number of leaves, at most features of them
// split anywhere, whose conditions compare with one of few numbers, so that
// many are equal.
func (e *ensemble) grow(r *rand.Rand, tree int64, features, leaves int) {
	next := int64(0)
	var add func(leaves int) int64
	add = func(leaves int) int64 {
		id, at := next, len(e.nodeIDs)
		next++
		e.treeIDs, e.nodeIDs = append(e.treeIDs, tree), append(e.nodeIDs, id)
		e.featureIDs, e.at = append(e.featureIDs, 0), append(e.at, 0)
		e.yes, e.no, e.modes = append(e.yes, 0), append(e.no, 0), append(e.modes, "LEAF")
		if leaves == 1 {
			e.at[at] = float32(r.IntN(3)) // says nothing beside the score
			e.leafTrees, e.leafIDs, e.leafTargets = append(e.leafTrees, tree), append(e.leafIDs, id), append(e.leafTargets, 0)
			e.scores = append(e.scores, float32(r.NormFloat64()/10))
			return id
		}
		e.modes[at], e.featureIDs[at], e.at[at] = "BRANCH_LEQ", r.Int64N(int64(features)), float32(r.IntN(40)-20)/7
		left := 1 + r.IntN(leaves-1)
		e.yes[at] = add(left)
		e.no[at] = add(leaves - left)
		return id
	}
	add(leaves)
}

// model writes e as tools/bundle/build.py does a ranker, over features
// columns; more adds to the operator's attributes.
func (e *ensemble) model(features int, more ...[]byte) []byte {
	str := func(b []byte, num protowire.Number, s string) []byte {
		return protowire.AppendString(protowire.AppendTag(b, num, protowire.BytesType), s)
	}
	msg := func(b []byte, num protowire.Number, m []byte) []byte {
		return protowire.AppendBytes(protowire.AppendTag(b, num, protowire.BytesType), m)
	}
	num := func(b []byte, field protowire.Number, v int64) []byte {
		return protowire.AppendVarint(protowire.AppendTag(b, field, protowire.VarintType), uint64(v))
	}
	op := str(str(str(str(nil, 1, "features"), 2, "sums"), 4, "TreeEnsembleRegressor"), 7, "ai.onnx.ml")
	op = msg(op, 5, num(num(str(nil, 1, "n_targets"), 3, max(e.targets, 1)), 20, 2))
	for name, v := range map[string][]int64{
		"nodes_treeids": e.treeIDs, "nodes_nodeids": e.nodeIDs, "nodes_featureids": e.featureIDs, "nodes_truenodeids": e.yes, "nodes_falsenodeids": e.no,
		"target_treeids": e.leafTrees, "target_nodeids": e.leafIDs, "target_ids": e.leafTargets,
	} {
		a := str(nil, 1, name)
		for _, x := range v {
			a = num(a, 8, x)
		}
		op = msg(op, 5, num(a, 20, 7))
	}
	for name, v := range map[string][]float32{"nodes_values": e.at, "target_weights": e.scores} {
		a := str(nil, 1, name)
		for _, x := range v {
			a = protowire.AppendFixed32(protowire.AppendTag(a, 7, protowire.Fixed32Type), math.Float32bits(x))
		}
		op = msg(op, 5, num(a, 20, 6))
	}
	modes := str(nil, 1, "nodes_modes")
	for _, m := range e.modes {
		modes = str(modes, 9, m)
	}
	op = msg(op, 5, num(modes, 20, 8))
	for _, a := range more {
		op = msg(op, 5, a)
	}
	// A value's type is a tensor of float32, whose shape names C and counts
	// the features.
	value := func(name string, dims ...[]byte) []byte {
		var shape []byte
		for _, d := range dims {
			shape = msg(shape, 1, d)
		}
		return msg(str(nil, 1, name), 2, msg(nil, 1, msg(num(nil, 1, 1), 2, shape)))
	}
	rows := str(nil, 2, "C")
	graph := msg(msg(nil, 1, op), 1, str(str(str(str(nil, 1, "sums"), 1, "axis1"), 2, "score"), 4, "Squeeze"))
	graph = str(graph, 2, "tree_ranker")
	graph = msg(graph, 5, str(num(num(num(nil, 1, 1), 2, 7), 7, 1), 8, "axis1"))
	graph = msg(msg(graph, 11, value("features", rows, num(nil, 1, int64(features)))), 12, value("score", rows))
	model := msg(num(nil, 1, 8), 7, graph)
	return msg(msg(model, 8, num(str(nil, 1, ""), 2, 17)), 8, num(str(nil, 1, "ai.onnx.ml"), 2, 3))
}

// The trees that Go runs give ONNX Runtime's scores to the bit, on random
// ensembles and on 1 to 512 rows, many of which hold a number that a condition
// compares with, and some an infinite one or none, which no feature is.
func TestTreesMatchONNXRuntime(t *testing.T) {
	initORT(t)
	r := rand.New(rand.NewPCG(210, 1))
	for n := range 60 {
		features, count := 1+r.IntN(12), 1+r.IntN(320)
		var e ensemble
		for tree := range count {
			e.grow(r, int64(tree), features, 1+r.IntN(maxLeaves))
		}
		model := e.model(features)
		k, err := NewRanker(model, features, 512)
		if err != nil {
			t.Fatal(err)
		}
		other, err := NewRanker(onnxtest.WithIdleNode(model), features, 512)
		if err != nil {
			t.Fatal(err)
		}
		if k.trees == nil || other.trees != nil {
			t.Fatalf("ensemble %d of %d trees: Go runs it %v, and with a node more %v", n, count, k.trees != nil, other.trees != nil)
		}
		for _, rows := range []int{1, 512, 1 + r.IntN(512), 1 + r.IntN(512)} {
			x := make([]float32, rows*features)
			for i := range x {
				switch x[i] = float32(r.NormFloat64()); r.IntN(100) {
				case 0:
					x[i] = float32(math.NaN())
				case 1:
					x[i] = float32(math.Inf(1 - 2*r.IntN(2)))
				default:
					if r.IntN(2) == 0 {
						x[i] = e.at[r.IntN(len(e.at))]
					}
				}
			}
			got, err := k.Rank(context.Background(), x)
			if err != nil {
				t.Fatal(err)
			}
			scores, err := other.Rank(context.Background(), x)
			if err != nil {
				t.Fatal(err)
			}
			for i, want := range scores {
				if math.Float32bits(got[i]) != math.Float32bits(want) {
					t.Fatalf("ensemble %d of %d trees: row %d scores %g, ONNX Runtime's %g", n, count, i, got[i], want)
				}
			}
		}
		if err := errors.Join(k.Close(), other.Close()); err != nil {
			t.Fatal(err)
		}
	}
}

// build.py's own trees run in Go; a model that is anything else, or whose
// trees Go would score otherwise, stays with ONNX Runtime.
func TestTreesTakeOnlyTheirOwn(t *testing.T) {
	const features = 3
	r := rand.New(rand.NewPCG(210, 2))
	of := func(leaves int) *ensemble {
		var e ensemble
		e.grow(r, 0, features, 4)
		e.grow(r, 1, features, leaves)
		return &e
	}
	strict := of(4)
	for i, m := range strict.modes {
		if m == "BRANCH_LEQ" {
			strict.modes[i] = "BRANCH_LT"
		}
	}
	// with changes the scores of an ensemble whose tree 0 has the leaf leafIDs[0].
	with := func(change func(e *ensemble)) []byte {
		e := of(4)
		change(e)
		return e.model(features)
	}
	// many returns an ensemble of count trees.
	many := func(count int64) []byte {
		var e ensemble
		for tree := range count {
			e.grow(r, tree, features, 2)
		}
		return e.model(features)
	}
	score := func(e *ensemble, tree, node, target int64) {
		e.leafTrees, e.leafIDs, e.leafTargets, e.scores = append(e.leafTrees, tree), append(e.leafIDs, node), append(e.leafTargets, target), append(e.scores, 0.5)
	}
	str := func(num protowire.Number, s string) []byte {
		return protowire.AppendString(protowire.AppendTag(nil, num, protowire.BytesType), s)
	}
	mean := append(append(str(1, "aggregate_function"), str(4, "AVERAGE")...), protowire.AppendVarint(protowire.AppendTag(nil, 20, protowire.VarintType), 3)...)
	for name, c := range map[string]struct {
		model    []byte
		features int
		trees    bool
	}{
		"build.py's":            {onnxtest.Model(t, "stream_ranker.onnx"), 11, true},
		"a tree of 8 leaves":    {of(8).model(features), features, true},
		"a tree of 9 leaves":    {of(9).model(features), features, false},
		"1000 trees":            {many(maxTrees), features, true},
		"1001 trees":            {many(maxTrees + 1), features, false},
		"x < t":                 {strict.model(features), features, false},
		"the mean of the trees": {of(4).model(features, mean), features, false},
		"two scores for a leaf": {with(func(e *ensemble) { score(e, 0, e.leafIDs[0], 0) }), features, false},
		"a leaf without a score": {with(func(e *ensemble) {
			e.leafTrees, e.leafIDs, e.leafTargets, e.scores = e.leafTrees[1:], e.leafIDs[1:], e.leafTargets[1:], e.scores[1:]
		}), features, false},
		"a score for a branch": {with(func(e *ensemble) { score(e, 0, 0, 0) }), features, false},
		"a score for no node":  {with(func(e *ensemble) { score(e, 0, 99, 0) }), features, false},
		"a score for target 1": {with(func(e *ensemble) { e.leafTargets[0] = 1 }), features, false},
		"a linear score":       {onnxtest.Model(t, "linear_ranker.onnx"), testFeatures, false},
		"cut off":              {of(4).model(features)[:500], features, false},
	} {
		got, err := readTrees(c.model, c.features)
		if (err == nil) != c.trees {
			t.Errorf("%s: %v, want trees: %v", name, err, c.trees)
		}
		if err != nil && got != nil {
			t.Errorf("%s: trees with the error %v", name, err)
		}
	}
	if _, err := readTrees(of(9).model(features), features); !errors.Is(err, errNotTrees) {
		t.Errorf("a tree of 9 leaves: %v", err)
	}

	initORT(t)
	k, err := NewRanker(of(5).model(features), features, 512)
	if err != nil {
		t.Fatal(err)
	}
	t.Cleanup(func() {
		if err := k.Close(); err != nil {
			t.Error(err)
		}
	})
	trees := k.trees
	if trees == nil {
		t.Fatal("the trees do not give their own scores")
	}
	for tree := range trees.leaves { // the check at the load finds another score
		leaf := &trees.leaves[tree][0]
		was := *leaf
		*leaf += 0.001
		k.trees = trees
		if err := k.Confirm(trees.edges()); err != nil || k.trees != nil {
			t.Errorf("tree %d with another score passes: %v", tree, err)
		}
		*leaf = was
	}
}

// The rows of the check at the load fall into every leaf that a row can fall
// into, so that a leaf read with another score is found.
func TestEdgesReachEveryLeaf(t *testing.T) {
	const features = 3
	r := rand.New(rand.NewPCG(210, 3))
	var e ensemble
	for tree := range int64(100) {
		e.grow(r, tree, features, maxLeaves)
	}
	k, err := readTrees(e.model(features), features)
	if err != nil {
		t.Fatal(err)
	}
	type leaf struct{ tree, leaf int }
	reached := func(rows []float32) map[leaf]bool {
		out := map[leaf]bool{}
		for tree := range k.leaves {
			one := trees{at: k.at, left: k.left, leaves: make([][maxLeaves]float32, len(k.leaves))}
			for l := range maxLeaves {
				one.leaves[tree][l] = float32(l)
			}
			for _, l := range one.rank(rows) {
				out[leaf{tree, int(l)}] = true
			}
		}
		return out
	}
	rows := make([]float32, 20000*features)
	for i := range rows {
		rows[i] = float32(r.IntN(42)-21) / 7
	}
	checked := reached(k.edges())
	for l := range reached(rows) {
		if !checked[l] {
			t.Errorf("no row of the check falls into leaf %d of tree %d", l.leaf, l.tree)
		}
	}
}
