package annshard_test

import (
	"bytes"
	"context"
	"fmt"
	"math/rand/v2"
	"net"
	"net/netip"
	"testing"
	"time"

	"google.golang.org/grpc"
	"google.golang.org/grpc/backoff"

	"github.com/sHyanorn/recserve/internal/annshard"
	"github.com/sHyanorn/recserve/internal/annshard/annshardtest"
	"github.com/sHyanorn/recserve/internal/shard"
	"github.com/sHyanorn/recserve/internal/shard/shardtest"
)

// dnsReply returns a DNS server's reply to query: ips to a question for IPv4
// addresses, none to another, and without ips that there is no such name.
func dnsReply(query []byte, ips []netip.Addr) []byte {
	end := 12 // after the header the question: labels, each after its length, a 0, the type and the class
	for query[end] != 0 {
		end += int(query[end]) + 1
	}
	end += 5
	reply := append([]byte{query[0], query[1], 0x81, 0x80, 0, 1, 0, 0, 0, 0, 0, 0}, query[12:end]...)
	if len(ips) == 0 {
		reply[3] |= 3 // NXDOMAIN
		return reply
	}
	if query[end-3] == 1 { // type A
		reply[7] = byte(len(ips))
		for _, ip := range ips {
			reply = append(reply, 0xc0, 12, 0, 1, 0, 1, 0, 0, 0, 0, 0, 4) // the question's name, A, IN, for 0 s, 4 bytes
			reply = append(reply, ip.AsSlice()...)
		}
	}
	return reply
}

// A replica whose name does not resolve, as a stopped container's, is used
// soon after it does: the wait between tries to connect that the client sets
// holds for the name too, where gRPC's resolver waits 1 s, then longer each
// time, up to two minutes (D177). A name with several addresses leads to the
// one where the replica is.
func TestReplicaWhoseNameResolvesLater(t *testing.T) {
	root := t.TempDir()
	m := shardtest.RandomMatrix(rand.New(rand.NewPCG(1, 0)), 20, 3)
	version := annshardtest.WriteVectors(t, root, m)
	replica := netip.MustParseAddrPort(annshardtest.Start(t, root))

	server, err := net.ListenPacket("udp", "127.0.0.1:0")
	if err != nil {
		t.Fatal(err)
	}
	defer server.Close() //nolint:errcheck // the test is over
	const failures = 3
	lastFailed := make(chan time.Time, 1)
	go func() {
		query := make([]byte, 1500)
		for tries := 0; ; {
			n, from, err := server.ReadFrom(query)
			if err != nil {
				return
			}
			if bytes.HasPrefix(query[12:n], []byte("\x09replica-0\x04test\x00\x00\x01")) { // type A
				tries++
			}
			var ips []netip.Addr
			if tries > failures {
				ips = []netip.Addr{netip.MustParseAddr("127.0.0.2"), replica.Addr()} // nothing listens at the first
			}
			server.WriteTo(dnsReply(query[:n], ips), from) //nolint:errcheck // the client asks again
			if tries == failures {
				select {
				case lastFailed <- time.Now():
				default:
				}
			}
		}
	}()
	defer func(r *net.Resolver) { net.DefaultResolver = r }(net.DefaultResolver)
	net.DefaultResolver = &net.Resolver{PreferGo: true, Dial: func(ctx context.Context, _, _ string) (net.Conn, error) {
		return new(net.Dialer).DialContext(ctx, "udp", server.LocalAddr().String())
	}}

	const wait = 100 * time.Millisecond
	c := annshardtest.Dial(t, [][]string{{fmt.Sprint("replica-0.test:", replica.Port())}}, annshard.Options{
		Config: shard.Config{Shards: 1, Mode: shard.Exact},
		Dial:   []grpc.DialOption{grpc.WithNoProxy(), grpc.WithConnectParams(grpc.ConnectParams{Backoff: backoff.Config{BaseDelay: wait, Multiplier: 1, MaxDelay: wait}, MinConnectTimeout: time.Second})},
	})
	ctx, cancel := context.WithTimeout(context.Background(), 20*time.Second)
	defer cancel()
	for {
		if _, err = c.Prepare(ctx, version, m.Rows()-1); err == nil {
			break
		}
		if ctx.Err() != nil {
			t.Fatal(err)
		}
		time.Sleep(wait / 10)
	}
	if took := time.Since(<-lastFailed); took > time.Second {
		t.Errorf("the replica was prepared %v after its name last failed to resolve, with %v between tries to connect", took, wait)
	}
}
