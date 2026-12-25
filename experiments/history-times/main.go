// Command history-times asks a Valkey for a customer's latest 500 stored
// events as internal/history reads them, by their members alone, and with the
// scores, which are the events' times (docs/DECISIONS.md D239 to D244). It
// writes a table of what the two take. It writes three keys, h:times-*, and
// takes them away at the end.
//
// usage: history-times ADDRESS
package main

import (
	"context"
	"fmt"
	"io"
	"log"
	"math/rand"
	"net"
	"os"
	"slices"
	"strings"
	"time"

	"github.com/valkey-io/valkey-go"
)

const (
	first  = 1545696000000 // the time of the first event, in ms; one follows every hour
	rounds = 20000
	warmup = 2000
	most   = 500 // recommend.MaxRecent
)

func main() {
	if len(os.Args) != 2 {
		log.Fatal("usage: history-times ADDRESS")
	}
	if err := run(os.Args[1]); err != nil {
		log.Fatal(err)
	}
}

func run(addr string) error {
	ctx := context.Background()
	c, err := valkey.NewClient(valkey.ClientOption{InitAddress: []string{addr}, DisableCache: true})
	if err != nil {
		return err
	}
	defer c.Close()
	r := rand.New(rand.NewSource(1))
	fmt.Println("| events | bytes stored | bytes of the reply | with the times | p50 | with the times | p99 | with the times |")
	fmt.Println("|---:|---:|---:|---:|---:|---:|---:|---:|")
	for _, events := range []int{20, 100, most} {
		key := fmt.Sprintf("h:times-%d", events)
		if err := c.Do(ctx, c.B().Del().Key(key).Build()).Error(); err != nil {
			return err
		}
		for k := range events {
			// An event's ID in 16 hex digits and an item's ID of ten characters, as X5's have.
			member := fmt.Sprintf("%016x%010x", r.Uint64(), r.Uint64()&0xffffffffff)
			if err := c.Do(ctx, c.B().Zadd().Key(key).ScoreMember().ScoreMember(float64(first+int64(k)*3_600_000), member).Build()).Error(); err != nil {
				return err
			}
		}
		stored, err := c.Do(ctx, c.B().MemoryUsage().Key(key).Build()).AsInt64()
		if err != nil {
			return err
		}
		took := [2][]time.Duration{}
		for turn := range 2 * (warmup + rounds) { // the two take turns
			q := c.B().Zrange().Key(key).Min("+inf").Max("0").Byscore().Rev().Limit(0, most)
			start, n := time.Now(), 0
			if turn%2 == 1 {
				z, err := c.Do(ctx, q.Withscores().Build()).AsZScores()
				if n = len(z); err != nil || n > 0 && z[n-1].Score != first {
					return fmt.Errorf("the times: %v, %w", z, err)
				}
			} else {
				v, err := c.Do(ctx, q.Build()).AsStrSlice()
				if n = len(v); err != nil {
					return err
				}
			}
			if n != events {
				return fmt.Errorf("%d events, want %d", n, events)
			}
			if turn >= 2*warmup {
				took[turn%2] = append(took[turn%2], time.Since(start))
			}
		}
		var bytes [2]int
		for w, more := range []string{"", " WITHSCORES"} {
			if bytes[w], err = reply(addr, "ZRANGE "+key+" +inf 0 BYSCORE REV LIMIT 0 500"+more); err != nil {
				return err
			}
		}
		for _, t := range took {
			slices.Sort(t)
		}
		at := func(w, percent int) float64 { return float64(took[w][rounds*percent/100].Microseconds()) / 1000 }
		fmt.Printf("| %d | %d | %d | %d | %.3f ms | %.3f ms | %.3f ms | %.3f ms |\n", events, stored, bytes[0], bytes[1], at(0, 50), at(1, 50), at(0, 99), at(1, 99))
		if err := c.Do(ctx, c.B().Del().Key(key).Build()).Error(); err != nil {
			return err
		}
	}
	return nil
}

// reply returns the bytes of the answer to one command on a connection of its
// own, in the protocol that the client speaks, RESP3.
func reply(addr, command string) (int, error) {
	n := [2]int{}
	for k, commands := range []string{"HELLO 3\r\n", "HELLO 3\r\n" + command + "\r\n"} {
		conn, err := net.Dial("tcp", addr)
		if err != nil {
			return 0, err
		}
		if _, err := io.Copy(conn, strings.NewReader(commands+"QUIT\r\n")); err != nil {
			return 0, err
		}
		got, err := io.Copy(io.Discard, conn) // the server closes after QUIT
		if err != nil {
			return 0, err
		}
		n[k] = int(got)
		if err := conn.Close(); err != nil {
			return 0, err
		}
	}
	return n[1] - n[0], nil
}
