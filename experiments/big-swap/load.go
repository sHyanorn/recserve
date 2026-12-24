//go:build ignore

// load swaps a gateway to another bundle under load and prints how long each
// kind of request waited before, during and after it, with the gateway's memory
// (docs/DECISIONS.md D175, D176). Requests are sent at fixed rates whether or
// not earlier ones have been answered, and a wait counts from the time a request
// was due. Every answer is checked: status 2xx, ten different items, none that
// the customer has. With the gateway's traces at -traces it also prints how long
// the ranker took (D179).
package main

import (
	"bufio"
	"bytes"
	"compress/gzip"
	"context"
	"encoding/json"
	"flag"
	"fmt"
	"io"
	"log"
	"math/rand/v2"
	"net"
	"net/http"
	"os"
	"slices"
	"strconv"
	"strings"
	"sync"
	"sync/atomic"
	"time"

	otlp "go.opentelemetry.io/proto/otlp/collector/trace/v1"
	"google.golang.org/grpc"
)

type sample struct {
	route string
	at    time.Duration // when it was due
	wait  time.Duration
	bad   string
	less  []string // what the answer says that it lacks
}

type phase struct {
	name     string
	from, to time.Duration
}

// each calls f with every row of a split file.
func each(path string, f func(user, item string, ts int64)) {
	fd, err := os.Open(path)
	if err != nil {
		log.Fatal(err)
	}
	defer fd.Close()
	z, err := gzip.NewReader(bufio.NewReaderSize(fd, 1<<20))
	if err != nil {
		log.Fatal(err)
	}
	lines := bufio.NewScanner(z)
	lines.Scan() // the header
	for lines.Scan() {
		c := strings.Split(lines.Text(), ",")
		ts, err := strconv.ParseInt(c[3], 10, 64)
		if err != nil {
			log.Fatal(err)
		}
		f(c[0], c[1], ts)
	}
	if err := lines.Err(); err != nil {
		log.Fatal(err)
	}
}

// rss returns the resident memory of a process in MiB.
func rss(pid int) int {
	status, err := os.ReadFile(fmt.Sprintf("/proc/%d/status", pid))
	if err != nil {
		log.Fatal(err)
	}
	var kib int
	_, after, _ := strings.Cut(string(status), "VmRSS:")
	fmt.Sscan(after, &kib)
	return kib >> 10
}

// collector gives take every span that a gateway sends.
type collector struct {
	otlp.UnimplementedTraceServiceServer
	take func(name string, from, to time.Time)
}

func (c collector) Export(_ context.Context, r *otlp.ExportTraceServiceRequest) (*otlp.ExportTraceServiceResponse, error) {
	for _, rs := range r.ResourceSpans {
		for _, ss := range rs.ScopeSpans {
			for _, s := range ss.Spans {
				c.take(s.Name, time.Unix(0, int64(s.StartTimeUnixNano)), time.Unix(0, int64(s.EndTimeUnixNano)))
			}
		}
	}
	return &otlp.ExportTraceServiceResponse{}, nil
}

func main() {
	addr := flag.String("addr", "127.0.0.1:8080", "the gateway")
	admin := flag.String("admin", "127.0.0.1:8081", "its admin API")
	files := flag.String("files", "", "the split files of the new export, the newest last: loaded, then swapped to")
	bundle := flag.String("bundle", "", "the bundle to swap to; empty for none, which ends the run after the preload")
	during := flag.String("during", "", "split files that are loaded from 5 s before the swap on, one event after another")
	pid := flag.Int("pid", 0, "the gateway's process")
	traces := flag.String("traces", "", "listen here for the gateway's traces, which its OTEL_EXPORTER_OTLP_ENDPOINT sends")
	rec := flag.Float64("recommend", 100, "requests a second to /v1/recommend, one in ten for a stranger")
	sim := flag.Float64("similar", 20, "requests a second to /v1/similar")
	evs := flag.Float64("events", 20, "requests a second to /v1/events, each with one purchase of a new customer, now")
	flag.Parse()
	paths := strings.Split(*files, ",")

	// The customers are 5,000 of the newest file's, with what they bought in a year.
	seen, items := map[string]bool{}, []string{}
	each(paths[len(paths)-1], func(u, _ string, _ int64) { seen[u] = true })
	each(paths[0], func(_, i string, _ int64) { items = append(items, i) }) // sold long enough to be in both bundles
	r := rand.New(rand.NewPCG(1, 0))
	users := []string{}
	for u := range seen {
		users = append(users, u)
	}
	slices.Sort(users)
	r.Shuffle(len(users), func(i, j int) { users[i], users[j] = users[j], users[i] })
	users = users[:min(5000, len(users))]
	own := map[string]map[string]bool{}
	for _, u := range users {
		own[u] = map[string]bool{}
	}
	year := time.Now().AddDate(-1, 0, 0).UnixMilli()
	for _, p := range paths {
		each(p, func(u, i string, ts int64) {
			if own[u] != nil && ts >= year {
				own[u][i] = true
			}
		})
	}

	client := &http.Client{Transport: &http.Transport{MaxIdleConnsPerHost: 512}, Timeout: 2 * time.Minute}
	start := time.Now()
	var mu sync.Mutex
	var samples []sample
	var loaded atomic.Bool // the gateway holds the new export
	ask := func(route, user, body string, due time.Time) {
		s := sample{route: route, at: due.Sub(start)}
		resp, err := client.Post("http://"+*addr+"/v1/"+route, "application/json", strings.NewReader(body))
		if err != nil {
			s.bad = "no answer"
		} else {
			var a struct {
				Items    []struct{ ID string }
				Degraded []string
			}
			err := json.NewDecoder(resp.Body).Decode(&a)
			resp.Body.Close()
			s.less = a.Degraded
			got := map[string]bool{}
			for _, i := range a.Items {
				got[i.ID] = true
				if loaded.Load() && own[user][i.ID] {
					s.bad = "an item that the customer has"
				}
			}
			switch {
			case resp.StatusCode/100 != 2:
				s.bad = resp.Status
			case route == "events":
			case err != nil || len(got) != 10:
				s.bad = "not ten items"
			}
		}
		s.wait = time.Since(due)
		mu.Lock()
		samples = append(samples, s)
		mu.Unlock()
	}
	if *traces != "" {
		listener, err := net.Listen("tcp", *traces)
		if err != nil {
			log.Fatal(err)
		}
		server := grpc.NewServer()
		otlp.RegisterTraceServiceServer(server, collector{take: func(name string, from, to time.Time) {
			if name == "ranker" {
				mu.Lock()
				defer mu.Unlock()
				samples = append(samples, sample{route: name, at: from.Sub(start), wait: to.Sub(from)})
			}
		}})
		go server.Serve(listener)
	}
	stop := make(chan struct{})
	var wg sync.WaitGroup
	send := func(rate float64, route string, next func() (user, body string)) {
		wg.Go(func() {
			for n := 0; ; n++ {
				due := start.Add(time.Duration(float64(n) / rate * float64(time.Second)))
				select {
				case <-stop:
					return
				case <-time.After(time.Until(due)):
				}
				user, body := next()
				wg.Go(func() { ask(route, user, body, due) })
			}
		})
	}
	random := func(seed uint64) *rand.Rand { return rand.New(rand.NewPCG(seed, 0)) }
	r1, r2, r3 := random(2), random(3), random(4)
	send(*rec, "recommend", func() (string, string) {
		u := users[r1.IntN(len(users))]
		if r1.IntN(10) == 0 {
			u = fmt.Sprint("stranger-", r1.Int32())
		}
		return u, fmt.Sprintf(`{"user_id":%q,"k":10}`, u)
	})
	send(*sim, "similar", func() (string, string) {
		return "", fmt.Sprintf(`{"item_id":%q,"k":10}`, items[r2.IntN(len(items))])
	})
	send(*evs, "events", func() (string, string) {
		return "", fmt.Sprintf(`{"events":[{"user_id":"new-%d","item_id":%q,"ts":%d,"kind":"purchase"}]}`, r3.Int64(), items[r3.IntN(len(items))], time.Now().UnixMilli())
	})

	memory := map[int]int{} // the most in each half second
	sampled := make(chan struct{})
	go func() {
		defer close(sampled)
		for {
			at := int(time.Since(start) / (500 * time.Millisecond))
			memory[at] = max(memory[at], rss(*pid))
			select {
			case <-stop:
				return
			case <-time.After(100 * time.Millisecond):
			}
		}
	}()
	tell := func(what, path string, body any) {
		b, _ := json.Marshal(body)
		t := time.Now()
		resp, err := http.Post("http://"+*admin+"/v1/admin/"+path, "application/json", bytes.NewReader(b))
		if err != nil {
			log.Fatal(err)
		}
		answer, _ := io.ReadAll(resp.Body)
		resp.Body.Close()
		if resp.StatusCode != http.StatusOK {
			log.Fatalf("%s: %s: %s", path, resp.Status, answer)
		}
		fmt.Printf("%s took %.1f s, from %d to %d\n", what, time.Since(t).Seconds(), t.UnixMilli(), time.Now().UnixMilli())
	}
	var phases []phase
	mark := func(name string, do func()) {
		from := time.Since(start)
		do()
		phases = append(phases, phase{name, from, time.Since(start)})
	}
	time.Sleep(5 * time.Second)
	mark("before", func() { time.Sleep(10 * time.Second) })
	mark("preload", func() { tell("preload", "preload", map[string]any{"files": paths}) })
	time.Sleep(2 * time.Second)
	loaded.Store(true)
	time.Sleep(3 * time.Second)
	if *during != "" {
		go tell("the preload beside it", "preload", map[string]any{"files": strings.Split(*during, ",")})
		time.Sleep(5 * time.Second)
	}
	if *bundle != "" {
		mark("swap", func() { tell("swap", "swap", map[string]any{"bundle": *bundle}) })
		if *during == "" {
			mark("after", func() { time.Sleep(20 * time.Second) })
		}
	}
	close(stop)
	wg.Wait()
	<-sampled
	if *traces != "" {
		time.Sleep(6 * time.Second) // the gateway sends its spans every 5 s
		mu.Lock()
		defer mu.Unlock()
	}

	for _, p := range phases {
		most := 0
		for at, m := range memory {
			if t := time.Duration(at) * 500 * time.Millisecond; t >= p.from.Truncate(500*time.Millisecond) && t < p.to {
				most = max(most, m)
			}
		}
		for _, route := range []string{"recommend", "ranker", "similar", "events"} {
			var ms []float64
			bad, less, sum, lack := map[string]int{}, map[string]int{}, 0.0, 0
			for _, s := range samples {
				if s.route == route && s.at >= p.from && s.at < p.to {
					ms = append(ms, s.wait.Seconds()*1000)
					sum += s.wait.Seconds() * 1000
					if s.bad != "" {
						bad[s.bad]++
					}
					if len(s.less) > 0 {
						lack++
					}
					for _, reason := range s.less {
						less[reason]++
					}
				}
			}
			slices.Sort(ms)
			if len(ms) == 0 {
				continue
			}
			fmt.Printf("%-7s %-9s requests %5d  mean %8.2f  p50 %8.2f  p99 %8.2f  max %8.2f ms  bad %v  incomplete %.2f%% %v  memory %d MiB\n",
				p.name, route, len(ms), sum/float64(len(ms)), ms[len(ms)/2], ms[len(ms)*99/100], ms[len(ms)-1], bad, 100*float64(lack)/float64(len(ms)), less, most)
		}
	}
}
