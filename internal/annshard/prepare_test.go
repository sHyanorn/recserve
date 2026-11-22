package annshard_test

import (
	"bytes"
	"context"
	"math/rand/v2"
	"runtime"
	"slices"
	"sync"
	"sync/atomic"
	"testing"
	"time"

	"google.golang.org/grpc"
	"google.golang.org/grpc/credentials/insecure"
	"google.golang.org/grpc/status"

	"github.com/sHyanorn/recserve/internal/annshard"
	"github.com/sHyanorn/recserve/internal/annshard/annshardpb"
	"github.com/sHyanorn/recserve/internal/annshard/annshardtest"
	"github.com/sHyanorn/recserve/internal/shard"
	"github.com/sHyanorn/recserve/internal/shard/shardtest"
)

// stuckPrepare is a server option that holds every Prepare until its
// context ends, and tells arrived when one came; the replica answers
// everything else.
func stuckPrepare(arrived chan<- struct{}) grpc.ServerOption {
	return grpc.UnaryInterceptor(func(ctx context.Context, req any, _ *grpc.UnaryServerInfo, handler grpc.UnaryHandler) (any, error) {
		if _, ok := req.(*annshardpb.PrepareRequest); !ok {
			return handler(ctx, req)
		}
		select {
		case arrived <- struct{}{}:
		default:
		}
		<-ctx.Done()
		return nil, status.FromContextError(ctx.Err()).Err()
	})
}

// delayPrepare is a server option that has every Prepare wait d before the
// replica runs it, whether or not its caller still waits: a replica that
// needs d to build.
func delayPrepare(d time.Duration) grpc.ServerOption {
	return grpc.UnaryInterceptor(func(ctx context.Context, req any, _ *grpc.UnaryServerInfo, handler grpc.UnaryHandler) (any, error) {
		if _, ok := req.(*annshardpb.PrepareRequest); ok {
			time.Sleep(d)
		}
		return handler(ctx, req)
	})
}

// noPrepareRunning fails the test if a call of Client.Prepare, or one of its
// calls to a replica, is still running.
func noPrepareRunning(t *testing.T) {
	t.Helper()
	buf := make([]byte, 1<<20)
	stacks := buf[:runtime.Stack(buf, true)]
	for _, name := range []string{"annshard.(*Client).Prepare", "annshard.prepareShard"} {
		if bytes.Contains(stacks, []byte(name)) {
			t.Fatalf("a call of Prepare runs after it returned:\n%s", stacks)
		}
	}
}

// Prepare waits for a replica whose Prepare does not return until its
// context ends, then fails if the replica's shard has no other, and leaves
// none of its calls running.
func TestPrepareFailsWhenItsContextEnds(t *testing.T) {
	r := rand.New(rand.NewPCG(10, 10))
	root := t.TempDir()
	v := annshardtest.WriteVectors(t, root, shardtest.RandomMatrix(r, 50, 2))
	arrived := make(chan struct{}, 1)
	c := annshardtest.Dial(t, [][]string{{annshardtest.Start(t, root, stuckPrepare(arrived))}}, annshard.Options{Config: shard.Config{Shards: 1, Mode: shard.Exact}, PrepareTimeout: 2 * time.Minute})
	const timeout = 200 * time.Millisecond
	start := time.Now() // before the context, whose deadline is then at least start + timeout
	ctx, cancel := context.WithTimeout(context.Background(), timeout)
	defer cancel()
	if _, err := c.Prepare(ctx, v, 50); err == nil {
		t.Fatal("prepared with the shard's only replica stuck")
	}
	if took := time.Since(start); took < timeout || took > time.Second {
		t.Fatalf("the Prepare whose context ended after %v took %v", timeout, took)
	}
	select {
	case <-arrived:
	case <-time.After(5 * time.Second):
		t.Fatal("no Prepare arrived")
	}
	noPrepareRunning(t)
}

// Prepare waits for the other replicas of a shard once one holds the
// version: a replica that needs a second more holds it when Prepare
// returns, so that losing the first replica leaves the shard served (D063,
// property 12).
func TestPrepareWaitsForTheShardsOtherReplicas(t *testing.T) {
	r := rand.New(rand.NewPCG(34, 34))
	root := t.TempDir()
	v := annshardtest.WriteVectors(t, root, shardtest.RandomMatrix(r, 50, 2))
	quick, slow := annshardtest.Start(t, root), annshardtest.Start(t, root, delayPrepare(time.Second))
	c := annshardtest.Dial(t, [][]string{{quick, slow}}, annshard.Options{Config: shard.Config{Shards: 1, Mode: shard.Exact}})
	if _, err := c.Prepare(context.Background(), v, 50); err != nil {
		t.Fatal(err)
	}
	for _, addr := range []string{quick, slow} {
		if !holdsShard(t, addr, v, 0, 1) {
			t.Errorf("replica %s does not hold the version once Prepare returned", addr)
		}
	}
}

// Prepare gives a replica whose Prepare does not return, with its
// connection up, the grace and no more: it returns once the shard's other
// replica has held the version for that long, leaving the stuck replica's
// call ended, and the shard is searchable (D063).
func TestPrepareLeavesAReplicaThatStalls(t *testing.T) {
	t.Parallel()
	r := rand.New(rand.NewPCG(35, 35))
	root := t.TempDir()
	v := annshardtest.WriteVectors(t, root, shardtest.RandomMatrix(r, 50, 2))
	arrived := make(chan struct{}, 1)
	stuck, quick := annshardtest.Start(t, root, stuckPrepare(arrived)), annshardtest.Start(t, root)
	c := annshardtest.Dial(t, [][]string{{stuck, quick}}, annshard.Options{Config: shard.Config{Shards: 1, Mode: shard.Exact}, PrepareTimeout: 2 * time.Minute})
	ctx, cancel := context.WithTimeout(context.Background(), 30*time.Second)
	defer cancel()
	start := time.Now()
	s, err := c.Prepare(ctx, v, 50)
	if err != nil {
		t.Fatal(err)
	}
	if took := time.Since(start); took < annshard.PrepareGrace || took > annshard.PrepareGrace+3*time.Second {
		t.Fatalf("Prepare with a stuck replica took %v, the grace is %v", took, annshard.PrepareGrace)
	}
	select {
	case <-arrived:
	default:
		t.Fatal("no Prepare reached the stuck replica")
	}
	if !holdsShard(t, quick, v, 0, 1) {
		t.Fatal("the other replica does not hold the version")
	}
	if _, err := s.Search(ctx, 0, []float32{1, 1}, 5, nil); err != nil {
		t.Fatal(err)
	}
	noPrepareRunning(t)
}

// prepares records the Prepares that reach a replica.
type prepares struct {
	mu  sync.Mutex
	got []prepared
}

type prepared struct {
	gateway  string
	sequence uint64
	serving  string
	at       time.Time
}

func (x *prepares) option() grpc.ServerOption {
	return grpc.UnaryInterceptor(func(ctx context.Context, req any, _ *grpc.UnaryServerInfo, handler grpc.UnaryHandler) (any, error) {
		if p, ok := req.(*annshardpb.PrepareRequest); ok {
			x.mu.Lock()
			x.got = append(x.got, prepared{p.GetGateway(), p.GetSequence(), p.GetServingVersion(), time.Now()})
			x.mu.Unlock()
		}
		return handler(ctx, req)
	})
}

// waitFor returns the Prepares recorded once there are n, failing the test
// if they are not there within d.
func (x *prepares) waitFor(t *testing.T, n int, d time.Duration) []prepared {
	t.Helper()
	for deadline := time.Now().Add(d); ; time.Sleep(10 * time.Millisecond) {
		x.mu.Lock()
		got := slices.Clone(x.got)
		x.mu.Unlock()
		if len(got) >= n {
			return got
		}
		if time.Now().After(deadline) {
			t.Fatalf("%d Prepares reached the replica within %v, want %d", len(got), d, n)
		}
	}
}

// Every Prepare of a client names the client and numbers itself, in the
// order the client sent them, and names the version served: the swap's, the
// watch's. A swap's Prepare has one number at every replica. Two clients
// are two gateways.
func TestPreparesCarryTheGatewaysClaim(t *testing.T) {
	r := rand.New(rand.NewPCG(36, 36))
	root := t.TempDir()
	v1 := annshardtest.WriteVectors(t, root, shardtest.RandomMatrix(r, 50, 2))
	v2 := annshardtest.WriteVectors(t, root, shardtest.RandomMatrix(r, 50, 2))
	seen := []*prepares{{}, {}}
	addrs := [][]string{{annshardtest.Start(t, root, seen[0].option()), annshardtest.Start(t, root, seen[1].option())}}
	cfg := shard.Config{Shards: 1, Mode: shard.Exact}
	var serves atomic.Pointer[string]
	c := annshardtest.Dial(t, addrs, annshard.Options{Config: cfg, Serving: func() string {
		if v := serves.Load(); v != nil {
			return *v
		}
		return ""
	}})
	ctx := context.Background()
	if _, err := c.Prepare(ctx, v1, 50); err != nil { // the first version, named served
		t.Fatal(err)
	}
	serves.Store(&v1)
	for _, x := range seen {
		x.waitFor(t, 2, 10*time.Second) // and the watch's
	}
	if _, err := c.Prepare(ctx, v2, 50); err != nil { // a swap, while v1 is served
		t.Fatal(err)
	}
	serves.Store(&v2)
	for _, x := range seen {
		x.waitFor(t, 4, 10*time.Second)
	}
	var gateway string
	for i, x := range seen {
		got := x.waitFor(t, 4, 0)[:4]
		if gateway == "" {
			gateway = got[0].gateway
		}
		for j, p := range got {
			if p.gateway != gateway || gateway == "" {
				t.Errorf("replica %d, Prepare %d: gateway %q, want %q", i, j, p.gateway, gateway)
			}
			if j > 0 && p.sequence <= got[j-1].sequence {
				t.Errorf("replica %d, Prepare %d: sequence %d after %d", i, j, p.sequence, got[j-1].sequence)
			}
		}
		for j, want := range []string{v1, v1, v1, v2} { // the swap names the version served when it is sent
			if got[j].serving != want {
				t.Errorf("replica %d, Prepare %d names %s served, want %s", i, j, got[j].serving, want)
			}
		}
	}
	for _, j := range []int{0, 2} {
		if a, b := seen[0].waitFor(t, 4, 0)[j].sequence, seen[1].waitFor(t, 4, 0)[j].sequence; a != b {
			t.Errorf("the swap's Prepare %d has sequence %d at one replica and %d at the other", j, a, b)
		}
	}
	other := annshardtest.Dial(t, addrs, annshard.Options{Config: cfg})
	if _, err := other.Prepare(ctx, v1, 50); err != nil {
		t.Fatal(err)
	}
	got := seen[0].waitFor(t, 5, 10*time.Second)
	if g := got[len(got)-1].gateway; g == "" || g == gateway {
		t.Errorf("a second client names itself %q, the first %q", g, gateway)
	}
}

// A gateway that serves a version tells its replicas again every
// claimEvery, whether they hold it or not, so that its claim does not lapse
// (D063).
func TestClaimIsRefreshed(t *testing.T) {
	t.Parallel()
	r := rand.New(rand.NewPCG(37, 37))
	root := t.TempDir()
	v := annshardtest.WriteVectors(t, root, shardtest.RandomMatrix(r, 50, 2))
	seen := &prepares{}
	c := annshardtest.Dial(t, [][]string{{annshardtest.Start(t, root, seen.option())}},
		annshard.Options{Config: shard.Config{Shards: 1, Mode: shard.Exact}, Serving: func() string { return v }})
	if _, err := c.Prepare(context.Background(), v, 50); err != nil {
		t.Fatal(err)
	}
	got := seen.waitFor(t, 3, annshard.ClaimEvery+10*time.Second) // the swap's, the watch's, a refresh
	if gap := got[2].at.Sub(got[1].at); gap < annshard.ClaimEvery-time.Second {
		t.Errorf("a refresh came %v after the watch's Prepare, the interval is %v", gap, annshard.ClaimEvery)
	}
	if got[2].sequence <= got[1].sequence || got[2].serving != v {
		t.Errorf("the refresh is %+v after %+v", got[2], got[1])
	}
}

// namings counts, by version, the Prepares that reach a replica naming it
// served.
type namings struct {
	mu sync.Mutex
	n  map[string]int
}

func (x *namings) option() grpc.ServerOption {
	return grpc.UnaryInterceptor(func(ctx context.Context, req any, _ *grpc.UnaryServerInfo, handler grpc.UnaryHandler) (any, error) {
		if p, ok := req.(*annshardpb.PrepareRequest); ok && p.GetServingVersion() != "" {
			x.mu.Lock()
			x.n[p.GetServingVersion()]++
			x.mu.Unlock()
		}
		return handler(ctx, req)
	})
}

func (x *namings) count(v string) int {
	x.mu.Lock()
	defer x.mu.Unlock()
	return x.n[v]
}

// holdsShard reports whether the replica at addr holds shard i of n of
// version.
func holdsShard(t *testing.T, addr, version string, i, n int) bool {
	t.Helper()
	conn, err := grpc.NewClient(addr, grpc.WithTransportCredentials(insecure.NewCredentials()))
	if err != nil {
		t.Fatal(err)
	}
	defer conn.Close() //nolint:errcheck // a probe
	ctx, cancel := context.WithTimeout(context.Background(), 2*time.Second)
	defer cancel()
	_, err = annshardpb.NewAnnShardClient(conn).Search(ctx, &annshardpb.SearchRequest{Index: exactIndex(version, i, n), Query: []float32{1, 1}, K: 1})
	return err == nil
}

// Two gateways share two shards of two replicas. Gateway B serves v1;
// gateway A prepares v2, activates it and stops. B's swap to v3, naming v1
// served, leaves every replica v1, which B goes on serving until it
// activates v3, although no request of B's named v1 since A's v2 (D057);
// A's claim holds v2 until it lapses (D063).
func TestSwapKeepsTheVersionServedAfterAnotherGatewayStops(t *testing.T) {
	r := rand.New(rand.NewPCG(15, 15))
	root := t.TempDir()
	write := func() string { return annshardtest.WriteVectors(t, root, shardtest.RandomMatrix(r, 50, 2)) }
	v1, v2, v3 := write(), write(), write()
	const shards, replicas = 2, 2
	addrs := make([][]string, shards)
	var seen []*namings
	for i := range addrs {
		for range replicas {
			x := &namings{n: map[string]int{}}
			seen = append(seen, x)
			addrs[i] = append(addrs[i], annshardtest.Start(t, root, x.option()))
		}
	}
	cfg := shard.Config{Shards: shards, Mode: shard.Exact}
	ctx := context.Background()
	serving := func(p *atomic.Pointer[string]) func() string {
		return func() string {
			if v := p.Load(); v != nil {
				return *v
			}
			return ""
		}
	}
	waitNamed := func(v string, n int) { // n Prepares naming v served at every replica
		t.Helper()
		for deadline := time.Now().Add(10 * time.Second); ; time.Sleep(10 * time.Millisecond) {
			all := true
			for _, x := range seen {
				all = all && x.count(v) >= n
			}
			if all {
				return
			}
			if time.Now().After(deadline) {
				t.Fatalf("not every replica had %d Prepares naming %s served within 10 s", n, v)
			}
		}
	}
	search := func(s *annshard.Shards) error {
		for i := range shards {
			if _, err := s.Search(ctx, i, []float32{1, 1}, 5, nil); err != nil {
				return err
			}
		}
		return nil
	}

	var bServes, aServes atomic.Pointer[string]
	b := annshardtest.Dial(t, addrs, annshard.Options{Config: cfg, Serving: serving(&bServes)})
	s1, err := b.Prepare(ctx, v1, 50)
	if err != nil {
		t.Fatal(err)
	}
	bServes.Store(&v1)
	waitNamed(v1, 2) // B's Prepare and its watch's

	a, err := annshard.Dial(addrs, annshard.Options{Config: cfg, Serving: serving(&aServes)})
	if err != nil {
		t.Fatal(err)
	}
	if _, err := a.Prepare(ctx, v2, 50); err != nil {
		t.Fatal(err)
	}
	aServes.Store(&v2)
	waitNamed(v2, 2) // A's Prepare and its watch's
	if err := a.Close(); err != nil {
		t.Fatal(err)
	}

	if _, err := b.Prepare(ctx, v3, 50); err != nil {
		t.Fatal(err)
	}
	for i, g := range addrs {
		for j, addr := range g {
			if !holdsShard(t, addr, v1, i, shards) {
				t.Errorf("replica %d of shard %d lacks v1, which B serves, once B prepared v3", j, i)
			}
			if !holdsShard(t, addr, v2, i, shards) { // A's claim has not lapsed (D063)
				t.Errorf("replica %d of shard %d lacks v2, which A served until it stopped, once B prepared v3", j, i)
			}
		}
	}
	if err := search(s1); err != nil {
		t.Errorf("B's search of v1 once B prepared v3: %v", err)
	}
}
