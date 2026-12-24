// hit: open-loop load on a gateway that checks every answer. Latency counts from the time a request was due.
package main

import (
	"bufio"
	"bytes"
	"compress/gzip"
	"encoding/json"
	"flag"
	"fmt"
	"io"
	"math/rand"
	"net/http"
	"os"
	"slices"
	"sort"
	"strconv"
	"strings"
	"sync"
	"time"
)

type req struct{ route, body, user, item string }
type res struct {
	route string
	at    time.Duration
	lat   time.Duration
	bad   string
	deg   string
	ver   string
}

func rows(path string, f func(u, i string, ts int64)) {
	fd, err := os.Open(path)
	if err != nil {
		panic(err)
	}
	z, _ := gzip.NewReader(bufio.NewReaderSize(fd, 1<<20))
	sc := bufio.NewScanner(z)
	sc.Scan()
	for sc.Scan() {
		p := strings.Split(sc.Text(), ",")
		ts, _ := strconv.ParseInt(p[3], 10, 64)
		f(p[0], p[1], ts)
	}
}

func main() {
	addr := flag.String("addr", "localhost:8080", "")
	admin := flag.String("admin", "localhost:8081", "")
	files := flag.String("files", "", "split files, the last the newest")
	rec := flag.Float64("rec", 0, "recommend/s")
	sim := flag.Float64("sim", 0, "similar/s")
	ev := flag.Float64("ev", 0, "events/s")
	dur := flag.Duration("d", 30*time.Second, "")
	swap := flag.String("swap", "", "bundle to swap to after 10 s; the run goes on 10 s after its answer")
	pre := flag.String("preload", "", "files to load before the swap")
	users := flag.Int("users", 5000, "")
	limit := flag.Duration("limit", 10*time.Minute, "")
	flag.Parse()
	rng := rand.New(rand.NewSource(1))
	fl := strings.Split(*files, ",")
	seen := map[string]bool{}
	items := []string{}
	rows(fl[len(fl)-1], func(u, i string, _ int64) { seen[u] = true; items = append(items, i) })
	all := make([]string, 0, len(seen))
	for u := range seen {
		all = append(all, u)
	}
	slices.Sort(all)
	rng.Shuffle(len(all), func(a, b int) { all[a], all[b] = all[b], all[a] })
	all = all[:min(*users, len(all))]
	own := map[string]map[string]bool{}
	for _, u := range all {
		own[u] = map[string]bool{}
	}
	trained := map[string]bool{}
	rows(fl[0], func(_, i string, _ int64) { trained[i] = true })
	known := map[string]bool{} // has an item that the oldest file holds, and so perhaps a vector
	from := time.Now().Add(-365 * 24 * time.Hour).UnixMilli()
	for _, p := range fl {
		rows(p, func(u, i string, ts int64) {
			if m := own[u]; m != nil && ts >= from {
				m[i] = true
				known[u] = known[u] || trained[i]
			}
		})
	}
	cl := &http.Client{Transport: &http.Transport{MaxIdleConnsPerHost: 512, MaxConnsPerHost: 512}, Timeout: 30 * time.Second}
	var mu sync.Mutex
	var out []res
	start := time.Now()
	do := func(r req, due time.Time) {
		x := res{route: r.route, at: due.Sub(start)}
		rp, err := cl.Post("http://"+*addr+"/v1/"+r.route, "application/json", strings.NewReader(r.body))
		if err != nil {
			x.bad = "transport: " + err.Error()
			if i := strings.LastIndex(x.bad, ": "); i > 0 {
				x.bad = "transport" + x.bad[i:]
			}
		} else {
			b, _ := io.ReadAll(rp.Body)
			rp.Body.Close()
			var a struct {
				Items []struct {
					ID     string
					Source string
				}
				ModelVersion string `json:"model_version"`
				Degraded     []string
				Coverage     *struct{ Shards, Answered int }
			}
			if rp.StatusCode/100 != 2 {
				x.bad = fmt.Sprintf("status %d", rp.StatusCode)
			} else if r.route != "events" {
				if json.Unmarshal(b, &a) != nil {
					x.bad = "no JSON"
				}
				x.ver = a.ModelVersion
				slices.Sort(a.Degraded)
				x.deg = strings.Join(a.Degraded, "+")
				ids := map[string]bool{}
				for _, i := range a.Items {
					if ids[i.ID] {
						x.bad = "an item twice"
					}
					ids[i.ID] = true
					if own[r.user][i.ID] {
						x.bad = "an item the customer has"
					}
					if i.ID == r.item {
						x.bad = "the asked item"
					}
				}
				if len(a.Items) != 10 && x.bad == "" {
					x.bad = fmt.Sprintf("%d items", len(a.Items))
				}
				if r.route == "recommend" && known[r.user] && a.Coverage == nil && x.bad == "" {
					x.bad = "known customer as a stranger"
				}
			}
		}
		x.lat = time.Since(due)
		mu.Lock()
		out = append(out, x)
		mu.Unlock()
	}
	stop := make(chan struct{})
	var wg sync.WaitGroup
	gen := func(rate float64, seed int64, mk func(*rand.Rand) req) {
		if rate <= 0 {
			return
		}
		r := rand.New(rand.NewSource(seed))
		wg.Add(1)
		go func() {
			defer wg.Done()
			for n := 0; ; n++ {
				due := start.Add(time.Duration(float64(n) / rate * 1e9))
				if d := time.Until(due); d > 0 {
					time.Sleep(d)
				}
				select {
				case <-stop:
					return
				default:
				}
				q := mk(r)
				wg.Add(1)
				go func() { defer wg.Done(); do(q, due) }()
			}
		}()
	}
	gen(*rec, 2, func(r *rand.Rand) req {
		if r.Intn(10) == 0 {
			return req{route: "recommend", body: fmt.Sprintf(`{"user_id":"stranger-%d","k":10}`, r.Intn(1<<30))}
		}
		u := all[r.Intn(len(all))]
		return req{route: "recommend", user: u, body: fmt.Sprintf(`{"user_id":%q,"k":10}`, u)}
	})
	gen(*sim, 3, func(r *rand.Rand) req {
		i := items[r.Intn(len(items))]
		return req{route: "similar", item: i, body: fmt.Sprintf(`{"item_id":%q,"k":10}`, i)}
	})
	gen(*ev, 4, func(r *rand.Rand) req {
		return req{route: "events", body: fmt.Sprintf(`{"events":[{"user_id":"new-%d","item_id":%q,"ts":%d,"kind":"purchase"}]}`, r.Intn(1<<30), items[r.Intn(len(items))], time.Now().UnixMilli())}
	})
	type phase struct {
		name     string
		from, to time.Duration
	}
	ph := []phase{}
	if *swap == "" {
		time.Sleep(*dur)
		ph = append(ph, phase{"rest", 5 * time.Second, *dur})
	} else {
		post := func(path string, v any) time.Duration {
			b, _ := json.Marshal(v)
			t := time.Now()
			c := &http.Client{Timeout: *limit}
			rp, err := c.Post("http://"+*admin+"/v1/admin/"+path, "application/json", bytes.NewReader(b))
			if err != nil {
				fmt.Println(path, "failed:", err)
				return time.Since(t)
			}
			a, _ := io.ReadAll(rp.Body)
			rp.Body.Close()
			fmt.Printf("%s: status %d after %.1f s: %s\n", path, rp.StatusCode, time.Since(t).Seconds(), bytes.TrimSpace(a))
			return time.Since(t)
		}
		time.Sleep(15 * time.Second)
		t := time.Since(start)
		ph = append(ph, phase{"before", 5 * time.Second, t})
		if *pre != "" {
			post("preload", map[string]any{"files": strings.Split(*pre, ",")})
			ph = append(ph, phase{"preload", t, time.Since(start)})
			t = time.Since(start)
		}
		post("swap", map[string]any{"bundle": *swap})
		ph = append(ph, phase{"swap", t, time.Since(start)})
		t = time.Since(start)
		time.Sleep(20 * time.Second)
		ph = append(ph, phase{"after", t, time.Since(start)})
	}
	close(stop)
	wg.Wait()
	for _, p := range ph {
		for _, route := range []string{"recommend", "similar", "events"} {
			var l []float64
			bad, deg, ver := map[string]int{}, map[string]int{}, map[string]int{}
			for _, x := range out {
				if x.route != route || x.at < p.from || x.at >= p.to {
					continue
				}
				l = append(l, float64(x.lat.Microseconds())/1000)
				if x.bad != "" {
					bad[x.bad]++
				}
				if x.deg != "" {
					deg[x.deg]++
				}
				ver[x.ver]++
			}
			if len(l) == 0 {
				continue
			}
			sort.Float64s(l)
			q := func(f float64) float64 { return l[min(len(l)-1, int(f*float64(len(l))))] }
			fmt.Printf("%-8s %-9s %6.1f s n %6d  p50 %8.2f  p90 %8.2f  p99 %8.2f  max %9.2f ms  bad %v  degraded %v  versions %v\n", p.name, route, (p.to - p.from).Seconds(), len(l), q(.5), q(.9), q(.99), l[len(l)-1], bad, deg, ver)
		}
	}
}
