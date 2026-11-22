package annshard_test

import (
	"bytes"
	"context"
	"math/rand/v2"
	"os"
	"path/filepath"
	"slices"
	"sync"
	"testing"

	"google.golang.org/grpc"
	"google.golang.org/grpc/codes"
	"google.golang.org/grpc/credentials/insecure"
	"google.golang.org/grpc/status"

	"github.com/sHyanorn/recserve/internal/annshard/annshardpb"
	"github.com/sHyanorn/recserve/internal/annshard/annshardtest"
	"github.com/sHyanorn/recserve/internal/hnsw"
	"github.com/sHyanorn/recserve/internal/shard"
	"github.com/sHyanorn/recserve/internal/shard/shardtest"
	"github.com/sHyanorn/recserve/internal/vec"
)

// replica starts a replica over root and returns a client of it.
func replica(t *testing.T, root string) annshardpb.AnnShardClient {
	t.Helper()
	conn, err := grpc.NewClient(annshardtest.Start(t, root), grpc.WithTransportCredentials(insecure.NewCredentials()))
	if err != nil {
		t.Fatal(err)
	}
	t.Cleanup(func() { conn.Close() }) //nolint:errcheck // the test is over
	return annshardpb.NewAnnShardClient(conn)
}

func exactIndex(version string, i, n int) *annshardpb.Index {
	return &annshardpb.Index{Version: version, Shard: int32(i), Shards: int32(n), Mode: annshardpb.Mode_MODE_EXACT}
}

func wantCode(t *testing.T, err error, want codes.Code) {
	t.Helper()
	if status.Code(err) != want {
		t.Fatalf("err = %v, want code %v", err, want)
	}
}

// A replica's answer equals the search of the same shard built in this
// process, item by item and score by score, in both modes.
func TestSearchEqualsInProcess(t *testing.T) {
	r := rand.New(rand.NewPCG(1, 1))
	const n, dim, shards = 400, 3, 3
	m := shardtest.RandomMatrix(r, n, dim)
	root := t.TempDir()
	v1 := annshardtest.WriteVectors(t, root, m)
	c := replica(t, root)
	ctx := context.Background()
	for _, cfg := range []shard.Config{
		{Shards: shards, Mode: shard.Exact},
		{Shards: shards, Mode: shard.HNSW, HNSW: hnsw.Config{M: 8, EfConstruction: 50, Seed: 7}, Ef: 60},
	} {
		for i := range shards {
			ix := exactIndex(v1, i, shards)
			if cfg.Mode == shard.HNSW {
				ix.Mode, ix.HnswM, ix.HnswEfConstruction, ix.HnswSeed = annshardpb.Mode_MODE_HNSW, 8, 50, 7
			}
			if _, err := c.Prepare(ctx, &annshardpb.PrepareRequest{Index: ix}); err != nil {
				t.Fatal(err)
			}
			local, err := shard.BuildPart(m, cfg, i)
			if err != nil {
				t.Fatal(err)
			}
			for range 30 {
				q := []float32{float32(r.IntN(5) - 2), float32(r.IntN(5) - 2), float32(r.IntN(5) - 2)}
				k := 1 + r.IntN(n)
				seen := map[int32]bool{}
				var exclude []int32
				for range r.IntN(30) {
					id := int32(1 + r.IntN(n))
					seen[id] = true
					exclude = append(exclude, id)
				}
				want, err := local.Search(ctx, q, k, cfg.Ef, seen)
				if err != nil {
					t.Fatal(err)
				}
				got, err := c.Search(ctx, &annshardpb.SearchRequest{Index: ix, Query: q, K: int32(k), Exclude: exclude, Ef: int32(cfg.Ef)})
				if err != nil {
					t.Fatal(err)
				}
				hits := make([]vec.Hit, len(got.GetIds()))
				for j, id := range got.GetIds() {
					hits[j] = vec.Hit{ID: id, Score: got.GetScores()[j]}
				}
				if len(got.GetScores()) != len(hits) || !slices.Equal(hits, want) {
					t.Fatalf("%s shard %d, k %d:\n got %v\nwant %v", cfg.Mode, i, k, hits, want)
				}
			}
		}
	}
}

// A replica answers only from the index a request names: not before it is
// prepared, and not from another version, shard or split it holds.
func TestSearchNeedsTheNamedIndex(t *testing.T) {
	r := rand.New(rand.NewPCG(2, 2))
	root := t.TempDir()
	v1 := annshardtest.WriteVectors(t, root, shardtest.RandomMatrix(r, 50, 2))
	v2 := annshardtest.WriteVectors(t, root, shardtest.RandomMatrix(r, 50, 2))
	c := replica(t, root)
	ctx := context.Background()
	search := func(ix *annshardpb.Index) error {
		_, err := c.Search(ctx, &annshardpb.SearchRequest{Index: ix, Query: []float32{1, 1}, K: 5})
		return err
	}
	held := exactIndex(v1, 0, 2)
	wantCode(t, search(held), codes.FailedPrecondition)
	if _, err := c.Prepare(ctx, &annshardpb.PrepareRequest{Index: held}); err != nil {
		t.Fatal(err)
	}
	if err := search(held); err != nil {
		t.Fatal(err)
	}
	hnsw := exactIndex(v1, 0, 2)
	hnsw.Mode, hnsw.HnswM, hnsw.HnswEfConstruction = annshardpb.Mode_MODE_HNSW, 8, 50
	for _, other := range []*annshardpb.Index{exactIndex(v2, 0, 2), exactIndex(v1, 1, 2), exactIndex(v1, 0, 3), hnsw} {
		wantCode(t, search(other), codes.FailedPrecondition)
	}
}

func TestPrepare(t *testing.T) {
	r := rand.New(rand.NewPCG(3, 3))
	root := t.TempDir()
	m := shardtest.RandomMatrix(r, 50, 2)
	v1 := annshardtest.WriteVectors(t, root, m)
	c := replica(t, root)
	ctx := context.Background()
	prepare := func(ix *annshardpb.Index) error {
		_, err := c.Prepare(ctx, &annshardpb.PrepareRequest{Index: ix})
		return err
	}

	// Concurrent and repeated requests for one index all succeed.
	errs := make([]error, 8)
	var wg sync.WaitGroup
	for i := range errs {
		wg.Go(func() { errs[i] = prepare(exactIndex(v1, 0, 1)) })
	}
	wg.Wait()
	for _, err := range append(errs, prepare(exactIndex(v1, 0, 1))) {
		if err != nil {
			t.Fatal(err)
		}
	}

	wantCode(t, prepare(exactIndex("v9", 0, 1)), codes.NotFound)

	// A directory that holds another version than its name says.
	v2 := annshardtest.WriteVectors(t, root, shardtest.RandomMatrix(r, 50, 2))
	if err := os.Rename(filepath.Join(root, v2), filepath.Join(root, "v3")); err != nil {
		t.Fatal(err)
	}
	wantCode(t, prepare(exactIndex("v3", 0, 1)), codes.FailedPrecondition)

	// Other vectors under a version's name, listed in its manifest with their
	// own checksum: the version is not the one the files give (D046).
	other := t.TempDir()
	v4 := annshardtest.WriteVectors(t, root, shardtest.RandomMatrix(r, 50, 2))
	impostor := filepath.Join(other, annshardtest.WriteVectors(t, other, shardtest.RandomMatrix(r, 50, 2)))
	for _, name := range []string{"manifest.json", "items.npy"} {
		data, err := os.ReadFile(filepath.Join(impostor, name))
		if err != nil {
			t.Fatal(err)
		}
		if name == "manifest.json" {
			data = bytes.Replace(data, []byte(filepath.Base(impostor)), []byte(v4), 1)
		}
		if err := os.WriteFile(filepath.Join(root, v4, name), data, 0o644); err != nil {
			t.Fatal(err)
		}
	}
	wantCode(t, prepare(exactIndex(v4, 0, 1)), codes.FailedPrecondition)

	// Vectors that are not the ones the manifest lists.
	m5 := shardtest.RandomMatrix(r, 50, 2)
	v5 := annshardtest.WriteVectors(t, root, m5)
	if err := os.WriteFile(filepath.Join(root, v5, "items.npy"), []byte("tampered"), 0o644); err != nil {
		t.Fatal(err)
	}
	wantCode(t, prepare(exactIndex(v5, 0, 1)), codes.FailedPrecondition)

	// A failed build is tried again by the next request.
	annshardtest.WriteVectors(t, root, m5)
	if err := prepare(exactIndex(v5, 0, 1)); err != nil {
		t.Fatal(err)
	}
}

func TestInvalidRequests(t *testing.T) {
	r := rand.New(rand.NewPCG(4, 4))
	root := t.TempDir()
	v1 := annshardtest.WriteVectors(t, root, shardtest.RandomMatrix(r, 50, 2))
	// A version must not lead out of the bundle root, here to a bundle
	// beside it in the test's temporary directory.
	outside := annshardtest.WriteVectors(t, filepath.Dir(root), shardtest.RandomMatrix(r, 50, 2))
	c := replica(t, root)
	ctx := context.Background()
	edit := func(f func(*annshardpb.Index)) *annshardpb.Index {
		ix := exactIndex(v1, 0, 2)
		f(ix)
		return ix
	}
	for name, ix := range map[string]*annshardpb.Index{
		"no index":        nil,
		"no version":      edit(func(ix *annshardpb.Index) { ix.Version = "" }),
		"parent":          edit(func(ix *annshardpb.Index) { ix.Version = ".." }),
		"path":            edit(func(ix *annshardpb.Index) { ix.Version = "../" + outside }),
		"shard too high":  edit(func(ix *annshardpb.Index) { ix.Shard = 2 }),
		"negative shard":  edit(func(ix *annshardpb.Index) { ix.Shard = -1 }),
		"no shards":       edit(func(ix *annshardpb.Index) { ix.Shards = 0 }),
		"no mode":         edit(func(ix *annshardpb.Index) { ix.Mode = annshardpb.Mode_MODE_UNSPECIFIED }),
		"HNSW parameters": edit(func(ix *annshardpb.Index) { ix.Mode, ix.HnswM = annshardpb.Mode_MODE_HNSW, 1 }),
	} {
		_, err := c.Prepare(ctx, &annshardpb.PrepareRequest{Index: ix})
		if status.Code(err) != codes.InvalidArgument {
			t.Errorf("prepare, %s: err = %v", name, err)
		}
	}
	ix := exactIndex(v1, 0, 2)
	if _, err := c.Prepare(ctx, &annshardpb.PrepareRequest{Index: ix}); err != nil {
		t.Fatal(err)
	}
	for name, req := range map[string]*annshardpb.SearchRequest{
		"no index":        {Query: []float32{1, 1}, K: 5},
		"query too short": {Index: ix, Query: []float32{1}, K: 5},
		"query too long":  {Index: ix, Query: []float32{1, 1, 1}, K: 5},
		"k 0":             {Index: ix, Query: []float32{1, 1}},
		"negative k":      {Index: ix, Query: []float32{1, 1}, K: -1},
	} {
		_, err := c.Search(ctx, req)
		if status.Code(err) != codes.InvalidArgument {
			t.Errorf("search, %s: err = %v", name, err)
		}
	}
	// k beyond the shard's items returns them all.
	got, err := c.Search(ctx, &annshardpb.SearchRequest{Index: ix, Query: []float32{1, 1}, K: 1 << 30})
	if err != nil || len(got.GetIds()) == 0 || len(got.GetIds()) > 50 {
		t.Fatalf("k = 2^30: %d items, %v", len(got.GetIds()), err)
	}
}

// A replica holds the indexes of the version its gateway claims to serve
// and of one more: preparing another drops the one that neither a search
// nor a Prepare named last, never the claimed one (D042, D063).
func TestKeepsTheVersionClaimedAndOneMore(t *testing.T) {
	r := rand.New(rand.NewPCG(5, 5))
	root := t.TempDir()
	write := func() string { return annshardtest.WriteVectors(t, root, shardtest.RandomMatrix(r, 50, 2)) }
	v1, v2, v3, v4 := write(), write(), write(), write()
	c := replica(t, root)
	ctx := context.Background()
	prepare := func(v string, shard int, serving string) {
		t.Helper()
		if _, err := c.Prepare(ctx, &annshardpb.PrepareRequest{Index: exactIndex(v, shard, 2), ServingVersion: serving}); err != nil {
			t.Fatal(err)
		}
	}
	search := func(v string, shard int) error {
		_, err := c.Search(ctx, &annshardpb.SearchRequest{Index: exactIndex(v, shard, 2), Query: []float32{1, 1}, K: 5})
		return err
	}
	// Two shards of a version are one version.
	prepare(v1, 0, v1)
	prepare(v1, 1, v1)
	prepare(v2, 0, v1)
	prepare(v2, 1, v1)
	for _, v := range []string{v1, v2} {
		for shard := range 2 {
			if err := search(v, shard); err != nil {
				t.Fatalf("%s shard %d: %v", v, shard, err)
			}
		}
	}
	// v1 is claimed: v3 replaces v2, whichever was named last.
	prepare(v3, 0, v1)
	wantCode(t, search(v2, 0), codes.FailedPrecondition)
	wantCode(t, search(v2, 1), codes.FailedPrecondition)
	for _, held := range []struct {
		v     string
		shard int
	}{{v1, 0}, {v1, 1}, {v3, 0}} {
		if err := search(held.v, held.shard); err != nil {
			t.Fatalf("%s shard %d: %v", held.v, held.shard, err)
		}
	}
	// The claim moves to v4, which is being prepared: of v1 and v3, which
	// no claim names, v3 was named longest ago, by this search of v1.
	if err := search(v1, 0); err != nil {
		t.Fatal(err)
	}
	prepare(v4, 0, v4)
	wantCode(t, search(v3, 0), codes.FailedPrecondition)
	// A Prepare names a version as a search does: of v4 and v2, which no
	// claim names once it moves to v3, v4 was named again by a Prepare.
	prepare(v2, 0, v4)
	prepare(v4, 0, "")
	prepare(v3, 0, v3)
	wantCode(t, search(v2, 0), codes.FailedPrecondition)
	for _, v := range []string{v3, v4} {
		if err := search(v, 0); err != nil {
			t.Fatalf("%s: %v", v, err)
		}
	}
	// A dropped version is prepared again on request.
	prepare(v2, 0, v3)
	if err := search(v2, 0); err != nil {
		t.Fatal(err)
	}
}

// A replica does not drop the version that the last Prepare to name one
// said its caller serves, whichever version was named last (D043). After a
// swap to v2, a request still running on v1 names v1 last; with no search
// of v2 since, as on a quiet gateway, the naming alone would have v3 replace
// v2, the version served. A Prepare that names no version keeps the last.
func TestKeepsTheServingVersion(t *testing.T) {
	r := rand.New(rand.NewPCG(6, 6))
	root := t.TempDir()
	write := func() string { return annshardtest.WriteVectors(t, root, shardtest.RandomMatrix(r, 50, 2)) }
	v1, v2, v3, v4 := write(), write(), write(), write()
	c := replica(t, root)
	ctx := context.Background()
	prepare := func(v, serving string) {
		t.Helper()
		if _, err := c.Prepare(ctx, &annshardpb.PrepareRequest{Index: exactIndex(v, 0, 1), ServingVersion: serving}); err != nil {
			t.Fatal(err)
		}
	}
	search := func(v string) error {
		_, err := c.Search(ctx, &annshardpb.SearchRequest{Index: exactIndex(v, 0, 1), Query: []float32{1, 1}, K: 5})
		return err
	}
	held := func(vs ...string) {
		t.Helper()
		for _, v := range vs {
			if err := search(v); err != nil {
				t.Fatalf("%s: %v", v, err)
			}
		}
	}
	prepare(v1, v1)
	prepare(v2, v1)
	held(v1)
	prepare(v3, v2)
	wantCode(t, search(v1), codes.FailedPrecondition)
	held(v2, v3) // v3 is named last
	prepare(v4, "")
	wantCode(t, search(v3), codes.FailedPrecondition)
	held(v2, v4)
}

// A replica is ready, by the standard health service, while it holds the
// version that the last Prepare to name one said its caller serves (D044):
// not before, and not while it cannot build that version, whatever else it
// holds.
func TestReadyWithTheServingVersion(t *testing.T) {
	r := rand.New(rand.NewPCG(8, 8))
	root, elsewhere := t.TempDir(), t.TempDir()
	v1 := annshardtest.WriteVectors(t, root, shardtest.RandomMatrix(r, 50, 2))
	v2 := annshardtest.WriteVectors(t, elsewhere, shardtest.RandomMatrix(r, 50, 2))
	addr := annshardtest.Start(t, root)
	conn, err := grpc.NewClient(addr, grpc.WithTransportCredentials(insecure.NewCredentials()))
	if err != nil {
		t.Fatal(err)
	}
	t.Cleanup(func() { conn.Close() }) //nolint:errcheck // the test is over
	c := annshardpb.NewAnnShardClient(conn)
	prepare := func(v, serving string) error {
		_, err := c.Prepare(context.Background(), &annshardpb.PrepareRequest{Index: exactIndex(v, 0, 1), ServingVersion: serving})
		return err
	}
	wantReady := func(want bool) {
		t.Helper()
		if got := annshardtest.Ready(t, addr); got != want {
			t.Fatalf("ready = %v, want %v", got, want)
		}
	}
	wantReady(false)
	if err := prepare(v1, v1); err != nil {
		t.Fatal(err)
	}
	wantReady(true)
	wantCode(t, prepare(v2, v1), codes.NotFound) // the next version
	wantReady(true)
	wantCode(t, prepare(v2, v2), codes.NotFound)
	wantReady(false)
	if err := os.Rename(filepath.Join(elsewhere, v2), filepath.Join(root, v2)); err != nil {
		t.Fatal(err)
	}
	if err := prepare(v2, v2); err != nil {
		t.Fatal(err)
	}
	wantReady(true)
}

// A Prepare keeps the version its caller serves, also after another
// gateway named a later version served and stopped. Gateway B serves v1;
// gateway A prepares v2, activates it and stops; B's swap to v3, naming v1
// served, drops v2, although v1 was named longer ago (D057).
func TestPrepareKeepsTheVersionItsGatewayServes(t *testing.T) {
	r := rand.New(rand.NewPCG(14, 14))
	root := t.TempDir()
	write := func() string { return annshardtest.WriteVectors(t, root, shardtest.RandomMatrix(r, 50, 2)) }
	v1, v2, v3 := write(), write(), write()
	c := replica(t, root)
	ctx := context.Background()
	prepare := func(v, serving string) {
		t.Helper()
		if _, err := c.Prepare(ctx, &annshardpb.PrepareRequest{Index: exactIndex(v, 0, 1), ServingVersion: serving}); err != nil {
			t.Fatal(err)
		}
	}
	search := func(v string) error {
		_, err := c.Search(ctx, &annshardpb.SearchRequest{Index: exactIndex(v, 0, 1), Query: []float32{1, 1}, K: 5})
		return err
	}
	prepare(v1, v1) // B's first
	prepare(v1, v1) // B's watch, once B activated v1
	prepare(v2, v2) // A's first
	prepare(v2, v2) // A's watch, once A activated v2; then A stops
	prepare(v3, v1) // B's swap, with no request of B's since
	for _, v := range []string{v1, v3} {
		if err := search(v); err != nil {
			t.Fatalf("%s: %v", v, err)
		}
	}
	wantCode(t, search(v2), codes.FailedPrecondition)
}
