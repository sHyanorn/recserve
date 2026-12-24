// send: the rows of split files as /v1/events, 1000 a request (the most it takes), in time order, one request at a time per connection.
package main

import (
	"bufio"
	"bytes"
	"compress/gzip"
	"flag"
	"fmt"
	"io"
	"net/http"
	"os"
	"sort"
	"strings"
	"sync"
	"sync/atomic"
	"time"
)

func main() {
	addr := flag.String("addr", "localhost:8080", "")
	conns := flag.Int("c", 4, "")
	flag.Parse()
	var bodies [][]byte
	n := 0
	for _, p := range flag.Args() {
		fd, err := os.Open(p)
		if err != nil {
			panic(err)
		}
		z, _ := gzip.NewReader(bufio.NewReader(fd))
		sc := bufio.NewScanner(z)
		sc.Scan()
		var b bytes.Buffer
		k := 0
		flush := func() {
			if k > 0 {
				b.WriteString("]}")
				bodies = append(bodies, bytes.Clone(b.Bytes()))
				b.Reset()
				k = 0
			}
		}
		for sc.Scan() {
			f := strings.Split(sc.Text(), ",")
			if k == 0 {
				b.WriteString(`{"events":[`)
			} else {
				b.WriteByte(',')
			}
			fmt.Fprintf(&b, `{"user_id":%q,"item_id":%q,"ts":%s,"kind":"purchase"}`, f[0], f[1], f[3])
			n++
			if k++; k == 1000 {
				flush()
			}
		}
		flush()
	}
	cl := &http.Client{Transport: &http.Transport{MaxIdleConnsPerHost: *conns}, Timeout: time.Minute}
	var next atomic.Int64
	var mu sync.Mutex
	codes := map[string]int{}
	var lat []float64
	t0 := time.Now()
	var wg sync.WaitGroup
	for range *conns {
		wg.Add(1)
		go func() {
			defer wg.Done()
			for {
				i := int(next.Add(1)) - 1
				if i >= len(bodies) {
					return
				}
				for try := 0; ; try++ {
					t := time.Now()
					r, err := cl.Post("http://"+*addr+"/v1/events", "application/json", bytes.NewReader(bodies[i]))
					s := ""
					if err != nil {
						s = "transport"
					} else {
						io.Copy(io.Discard, r.Body)
						r.Body.Close()
						s = fmt.Sprint(r.StatusCode)
					}
					mu.Lock()
					codes[s]++
					lat = append(lat, time.Since(t).Seconds()*1000)
					mu.Unlock()
					if s == "202" || s == "200" || try > 50 {
						break
					}
					time.Sleep(200 * time.Millisecond)
				}
			}
		}()
	}
	wg.Wait()
	sort.Float64s(lat)
	fmt.Printf("%d events in %d requests, %.1f s, %.0f events/s, answers %v, p50 %.1f p99 %.1f max %.1f ms\n", n, len(bodies), time.Since(t0).Seconds(), float64(n)/time.Since(t0).Seconds(), codes, lat[len(lat)/2], lat[len(lat)*99/100], lat[len(lat)-1])
}
