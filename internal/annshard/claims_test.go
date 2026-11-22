package annshard_test

import (
	"context"
	"io"
	"log/slog"
	"math/rand/v2"
	"net"
	"os"
	"path/filepath"
	"testing"
	"time"

	"google.golang.org/grpc"
	"google.golang.org/grpc/credentials/insecure"

	"github.com/sHyanorn/recserve/internal/annshard"
	"github.com/sHyanorn/recserve/internal/annshard/annshardpb"
	"github.com/sHyanorn/recserve/internal/annshard/annshardtest"
	"github.com/sHyanorn/recserve/internal/shard/shardtest"
)

// serve starts a replica over root whose claims lapse after lapse, and
// returns its address and a client of it.
func serve(t *testing.T, root string, lapse time.Duration) (string, annshardpb.AnnShardClient) {
	t.Helper()
	ln, err := net.Listen("tcp", "127.0.0.1:0")
	if err != nil {
		t.Fatal(err)
	}
	gs := grpc.NewServer(annshard.ServerOptions()...)
	s := annshard.NewServer(root, slog.New(slog.NewTextHandler(io.Discard, nil)))
	s.SetLapse(lapse)
	s.Register(gs)
	go gs.Serve(ln) //nolint:errcheck // ends with the Stop below
	t.Cleanup(gs.Stop)
	conn, err := grpc.NewClient(ln.Addr().String(), grpc.WithTransportCredentials(insecure.NewCredentials()))
	if err != nil {
		t.Fatal(err)
	}
	t.Cleanup(func() { conn.Close() }) //nolint:errcheck // the test is over
	return ln.Addr().String(), annshardpb.NewAnnShardClient(conn)
}

// gateway sends a gateway's Prepares to a replica for one shard: its name,
// and a sequence that counts them from 1.
type gateway struct {
	c    annshardpb.AnnShardClient
	name string
	seq  uint64
}

// prepare sends the next Prepare of version v, naming serving as served.
func (g *gateway) prepare(t *testing.T, v, serving string) {
	t.Helper()
	g.seq++
	if err := g.send(v, serving, g.seq); err != nil {
		t.Fatal(err)
	}
}

func (g *gateway) send(v, serving string, seq uint64) error {
	_, err := g.c.Prepare(context.Background(), &annshardpb.PrepareRequest{Index: exactIndex(v, 0, 1), ServingVersion: serving, Gateway: g.name, Sequence: seq})
	return err
}

// wantHeld checks which of the versions the replica holds, by a search.
func wantHeld(t *testing.T, c annshardpb.AnnShardClient, want map[string]bool) {
	t.Helper()
	for v, held := range want {
		_, err := c.Search(context.Background(), &annshardpb.SearchRequest{Index: exactIndex(v, 0, 1), Query: []float32{1, 1}, K: 5})
		if (err == nil) != held {
			t.Errorf("version %s: held = %v, want %v (%v)", v, err == nil, held, err)
		}
	}
}

// A Prepare that the gateway gave up on, run late, does not undo a later
// one from the same gateway. The gateway served v1 and swapped to v2, whose
// Prepare the replica did not run; it then swapped to v3, naming v2 served,
// and the replica ran that first. The late Prepare of v2, which names v1
// served, is older: the replica builds v2 and keeps both (D057).
func TestStaleClaimIsNotTaken(t *testing.T) {
	r := rand.New(rand.NewPCG(31, 31))
	root := t.TempDir()
	write := func() string { return annshardtest.WriteVectors(t, root, shardtest.RandomMatrix(r, 50, 2)) }
	v1, v2, v3 := write(), write(), write()
	addr, c := serve(t, root, annshard.ClaimLapse)
	g := &gateway{c: c, name: "g"}
	g.prepare(t, v1, v1) // 1: its first
	if err := g.send(v3, v2, 3); err != nil {
		t.Fatal(err)
	}
	if annshardtest.Ready(t, addr) {
		t.Fatal("ready without v2, the version its gateway serves")
	}
	if err := g.send(v2, v1, 2); err != nil {
		t.Fatal(err)
	}
	wantHeld(t, c, map[string]bool{v2: true, v3: true})
	if !annshardtest.Ready(t, addr) {
		t.Fatal("not ready holding v2, the version its gateway serves")
	}
}

// A replica keeps the version of every gateway that serves one, and one
// more, until a gateway's claim lapses. Gateway B serves v1; gateway A
// prepares v2, activates it and stops. B's swap to v3 leaves v1, v2 and v3
// on the replica. Once A has been silent for the lapse, B's swap to v4,
// with v3 served, leaves v3 and v4 (D057, D063).
func TestClaimsAreKeptPerGateway(t *testing.T) {
	const lapse = time.Second
	r := rand.New(rand.NewPCG(32, 32))
	root := t.TempDir()
	write := func() string { return annshardtest.WriteVectors(t, root, shardtest.RandomMatrix(r, 50, 2)) }
	v1, v2, v3, v4 := write(), write(), write(), write()
	_, c := serve(t, root, lapse)
	a, b := &gateway{c: c, name: "A"}, &gateway{c: c, name: "B"}
	b.prepare(t, v1, v1)
	b.prepare(t, v1, v1) // B's watch, once B activated v1
	a.prepare(t, v2, v2)
	a.prepare(t, v2, v2) // A's watch, once A activated v2; then A stops
	b.prepare(t, v3, v1) // B's swap, which A's claim and B's both outlast
	wantHeld(t, c, map[string]bool{v1: true, v2: true, v3: true})
	b.prepare(t, v3, v3) // B's watch, once B activated v3
	for end := time.Now().Add(lapse + 200*time.Millisecond); time.Now().Before(end); time.Sleep(100 * time.Millisecond) {
		b.prepare(t, v3, v3) // B's refreshes
	}
	b.prepare(t, v4, v3)
	wantHeld(t, c, map[string]bool{v1: false, v2: false, v3: true, v4: true})
}

// A replica is ready while it holds every version a live claim names, and
// at least one is: a claim for a version it cannot build holds it back
// until the claim lapses.
func TestReadyWhileItHoldsEveryVersionClaimed(t *testing.T) {
	const lapse = time.Second
	r := rand.New(rand.NewPCG(33, 33))
	root, elsewhere := t.TempDir(), t.TempDir()
	v1 := annshardtest.WriteVectors(t, root, shardtest.RandomMatrix(r, 50, 2))
	v2 := annshardtest.WriteVectors(t, elsewhere, shardtest.RandomMatrix(r, 50, 2))
	v3 := annshardtest.WriteVectors(t, elsewhere, shardtest.RandomMatrix(r, 50, 2))
	addr, c := serve(t, root, lapse)
	wantReady := func(want bool) {
		t.Helper()
		if got := annshardtest.Ready(t, addr); got != want {
			t.Fatalf("ready = %v, want %v", got, want)
		}
	}
	a, b := &gateway{c: c, name: "A"}, &gateway{c: c, name: "B"}
	wantReady(false)
	a.prepare(t, v1, v1)
	wantReady(true)
	b.seq++
	if err := b.send(v2, v2, b.seq); err == nil {
		t.Fatal("prepared v2 without its directory")
	}
	wantReady(false) // B serves v2, which the replica lacks
	if err := os.Rename(filepath.Join(elsewhere, v2), filepath.Join(root, v2)); err != nil {
		t.Fatal(err)
	}
	b.prepare(t, v2, v2)
	wantReady(true)
	b.seq++
	if err := b.send(v3, v3, b.seq); err == nil {
		t.Fatal("prepared v3 without its directory")
	}
	wantReady(false)
	a.prepare(t, v1, v1) // A's refresh does not undo B's claim
	wantReady(false)
	// B stops. A's refreshes go on, and each recomputes readiness.
	for end := time.Now().Add(lapse + 200*time.Millisecond); time.Now().Before(end); time.Sleep(100 * time.Millisecond) {
		a.prepare(t, v1, v1)
	}
	wantReady(true)
}
