//go:build ignore

// read prints how long the gateway's code takes to read a customer's latest
// 500, 1,000, 2,000 and 5,000 events before a time, from Valkey and from the
// gateway's own store (docs/DECISIONS.md, D231). Half of the customers have
// 50 events and half 6,000, so it also says what a longer limit costs those
// who have few. The reads are one after another, in an order drawn anew each
// round. It writes the customers' histories under names of its own and deletes
// them from Valkey at the end.
//
//	go run experiments/long-histories/read.go -valkey localhost:6379
package main

import (
	"context"
	"flag"
	"fmt"
	"log"
	"math/rand/v2"
	"slices"
	"time"

	"github.com/valkey-io/valkey-go"

	"github.com/sHyanorn/recserve/internal/history"
	"github.com/sHyanorn/recserve/internal/valkeyclient"
)

const (
	customers = 100 // of each kind
	few, many = 50, 6000
	items     = 4000 // a shop's, about as many as uci's
	retention = 365 * 24 * time.Hour
	now       = int64(1_700_000_000_000)
	budget    = 5 * time.Millisecond // SPEC §5, of the history read and the cache lookup together
)

var limits = []int{500, 1000, 2000, 5000}

func name(kind, n int) string { return fmt.Sprintf("long-histories-%d-%d", kind, n) }

func main() {
	log.SetFlags(0)
	addr := flag.String("valkey", "localhost:6379", "the Valkey of deploy/compose.yaml")
	rounds := flag.Int("rounds", 50, "reads of each customer with each limit")
	flag.Parse()
	ctx := context.Background()
	c, err := valkeyclient.New(*addr)
	if err != nil {
		log.Fatal(err)
	}
	defer c.Close()
	stores := []struct {
		name string
		s    history.Store
	}{{"Valkey", history.NewValkey(c, retention)}, {"the gateway's own", history.NewMemory(retention)}}

	r := rand.New(rand.NewPCG(1, 0))
	kinds := []int{few, many}
	for _, kind := range kinds {
		for n := range customers {
			events := make([]history.Event, kind)
			for i := range events {
				user, item := name(kind, n), fmt.Sprintf("i%06d", r.IntN(items))
				ts := now - 1 - r.Int64N(int64(retention/time.Millisecond)-2)
				events[i] = history.Event{ID: history.EventID(user, item, ts), User: user, Item: item, TS: ts}
			}
			for _, s := range stores {
				if err := s.s.Append(ctx, events); err != nil {
					log.Fatal(err)
				}
			}
		}
	}

	type read struct{ store, kind, customer, limit int }
	var reads []read
	for s := range stores {
		for _, kind := range kinds {
			for n := range customers {
				for _, limit := range limits {
					reads = append(reads, read{s, kind, n, limit})
				}
			}
		}
	}
	took := map[read][]time.Duration{}
	for round := range *rounds + 2 { // the first two are not counted
		r.Shuffle(len(reads), func(i, j int) { reads[i], reads[j] = reads[j], reads[i] })
		for _, q := range reads {
			began := time.Now()
			got, err := stores[q.store].s.Before(ctx, name(q.kind, q.customer), now, q.limit)
			d := time.Since(began)
			if err != nil || len(got) != min(q.kind, q.limit) {
				log.Fatalf("%+v: %d events, %v", q, len(got), err)
			}
			if round >= 2 {
				q.customer = 0
				took[q] = append(took[q], d)
			}
		}
	}

	fmt.Printf("%d customers with %d events and %d with %d, %d reads of each kind with each limit, one at a time.\n\n", customers, few, customers, many, customers**rounds)
	fmt.Println("| store | events of the customer | limit | read | p50, ms | p99, ms | the longest, ms | over the 5 ms budget | left of it at p99, ms |")
	fmt.Println("|---|---:|---:|---:|---:|---:|---:|---:|---:|")
	ms := func(d time.Duration) float64 { return float64(d) / 1e6 }
	for s, store := range stores {
		for _, kind := range kinds {
			for _, limit := range limits {
				d := took[read{s, kind, 0, limit}]
				slices.Sort(d)
				p99, late := d[len(d)*99/100], 0
				for _, x := range d {
					if x > budget {
						late++
					}
				}
				fmt.Printf("| %s | %d | %d | %d | %.3f | %.3f | %.3f | %d | %.2f |\n", store.name, kind, limit, min(kind, limit), ms(d[len(d)/2]), ms(p99), ms(d[len(d)-1]), late, ms(budget-p99))
			}
		}
	}
	err = c.Do(ctx, func(v valkey.Client) error {
		for _, kind := range kinds {
			for n := range customers {
				if err := v.Do(ctx, v.B().Del().Key("h:"+name(kind, n)).Build()).Error(); err != nil {
					return err
				}
			}
		}
		return nil
	})
	if err != nil {
		log.Fatal(err)
	}
}
