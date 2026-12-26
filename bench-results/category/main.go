// Command category asks how the ten items of a category's page are best found
// (docs/DECISIONS.md D306). It takes the categories of Amazon's metadata and
// asks for customers at the end of a bundle's data. It writes its tables to
// stdout.
//
// usage: category BUNDLE DATA META ORT_LIB
//
// DATA holds the three files of split.py for the category Shop, BUNDLE was built
// from them as docs/SHOPS.md has it, with --cutoff at the first event of the test
// file, and META is the .jsonl.gz with the categories.
package main

import (
	"bufio"
	"cmp"
	"compress/gzip"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"log"
	"maps"
	"math"
	"math/rand/v2"
	"os"
	"path/filepath"
	"slices"
	"strings"
	"time"

	"github.com/sHyanorn/recserve/internal/bundle"
	"github.com/sHyanorn/recserve/internal/dataset"
	"github.com/sHyanorn/recserve/internal/fresh"
	"github.com/sHyanorn/recserve/internal/history"
	"github.com/sHyanorn/recserve/internal/onnx"
	"github.com/sHyanorn/recserve/internal/recommend"
	"github.com/sHyanorn/recserve/internal/shard"
	"github.com/sHyanorn/recserve/internal/vec"
)

const (
	k         = 10
	day       = 24 * time.Hour
	retention = 365 * day // of the gateway of docs/SHOPS.md
	most      = 20        // categories of a size
	customers = 50        // asked for each of them, half of them its buyers where it has as many
	rounds    = 2         // of the timed requests
	judged    = 1000      // items bought later, for each size
)

var sizes = [][2]int{{8, 12}, {80, 125}, {800, 1250}, {3000, math.MaxInt}}

// The ways to the ten.
const (
	every   = iota // every item of the category is ranked
	sources        // each source with the filter and today's number: the 200 nearest, all bought together, the 100 best sellers
	filled         // the same, with as many of the nearest as make 512
	thrown         // today: 100 items of the whole shop, those of other categories thrown away
	sold           // the best sellers of the category in plain order
	ways
)

type world struct {
	b      *bundle.Bundle
	p      *recommend.Pipeline
	h      history.Store
	state  *fresh.State
	ts     int64
	in     map[string][]int32         // the items of each category, ascending
	names  map[string]map[string]bool // the same by raw ID
	bought map[string]map[int32]bool  // by customer, within the retention
	order  []int32                    // every item once: the best sellers of the window, then those of all time
}

type purchase struct {
	user string
	item int32
}

// question is one customer on the page of one category.
type question struct {
	user, category string
	item           string // that the customer went on to buy (found)
}

func main() {
	if len(os.Args) != 5 {
		log.Fatal("usage: category BUNDLE DATA META ORT_LIB")
	}
	if err := run(os.Args[1], os.Args[2], os.Args[3], os.Args[4]); err != nil {
		log.Fatal(err)
	}
}

func run(dir, data, meta, ort string) (err error) {
	if err := onnx.Init(ort); err != nil {
		return err
	}
	b, err := bundle.Load(dir, bundle.Options{})
	if err != nil {
		return err
	}
	defer func() { err = errors.Join(err, b.Close()) }()
	w := &world{b: b, h: history.NewMemory(retention), ts: b.TrainCutoffTS + 1, bought: map[string]map[int32]bool{}}
	if err := w.categories(meta); err != nil {
		return err
	}
	feed := fresh.NewFeed(retention)
	counts, counted := map[int32]int{}, map[purchase]bool{}
	for _, name := range []string{"train", "valid"} {
		rows, err := dataset.Read(filepath.Join(data, "Shop."+name+".csv.gz"))
		if err != nil {
			return err
		}
		events := make([]history.Event, len(rows))
		for i, r := range rows {
			events[i] = history.Event{ID: history.EventID(r.User, r.Item, r.TS), User: r.User, Item: r.Item, TS: r.TS}
			id, ok := b.Lookup(r.Item)
			if !ok || r.TS >= w.ts {
				return fmt.Errorf("the bundle does not end with the file %s", name)
			}
			if !counted[purchase{r.User, id}] {
				counted[purchase{r.User, id}] = true
				counts[id]++
			}
			if r.TS >= w.ts-retention.Milliseconds() {
				if w.bought[r.User] == nil {
					w.bought[r.User] = map[int32]bool{}
				}
				w.bought[r.User][id] = true
			}
		}
		if err := w.h.Append(context.Background(), events); err != nil {
			return err
		}
		feed.Add(events...)
	}
	state, release := feed.State("", b.ItemCount, b.Lookup)
	defer release()
	shards, err := shard.Build(b.Vectors, shard.DefaultConfig)
	if err != nil {
		return err
	}
	w.state, w.p = state, recommend.New(b, w.h, shards)
	w.p.Fresh = state
	w.order = state.BestSellers(w.ts, b.Stream.PopularWindowMS, b.ItemCount)
	first := map[int32]bool{}
	for _, id := range w.order {
		first[id] = true
	}
	w.order = append(w.order, slices.DeleteFunc(slices.SortedFunc(maps.Keys(counts), func(a, b int32) int {
		return cmp.Or(cmp.Compare(counts[b], counts[a]), cmp.Compare(a, b))
	}), func(id int32) bool { return first[id] })...)

	fmt.Printf("## %s: %d items, %d categories, vectors of %d, bundle %s\n", strings.TrimSuffix(filepath.Base(meta), ".jsonl.gz"), b.ItemCount, len(w.in), b.Dim, b.ModelVersion)
	later, err := dataset.Read(filepath.Join(data, "Shop.test.csv.gz"))
	if err != nil {
		return err
	}
	for _, table := range []func() error{w.same, w.strangers, func() error { return w.found(later) }, scan} {
		if err := table(); err != nil {
			return err
		}
	}
	return nil
}

// categories reads each item's path of categories. It is in the last and in all above it.
func (w *world) categories(path string) error {
	f, err := os.Open(path)
	if err != nil {
		return err
	}
	defer f.Close() //nolint:errcheck // read only
	z, err := gzip.NewReader(f)
	if err != nil {
		return err
	}
	w.in, w.names = map[string][]int32{}, map[string]map[string]bool{}
	s := bufio.NewScanner(z)
	s.Buffer(nil, 1<<26)
	for s.Scan() {
		var r struct {
			ID         string   `json:"parent_asin"`
			Categories []string `json:"categories"`
		}
		if err := json.Unmarshal(s.Bytes(), &r); err != nil {
			return err
		}
		id, ok := w.b.Lookup(r.ID)
		if !ok {
			continue
		}
		for n := range r.Categories {
			name := strings.Join(r.Categories[:n+1], " > ")
			if w.names[name] == nil {
				w.names[name] = map[string]bool{}
			}
			w.names[name][r.ID] = true
			w.in[name] = append(w.in[name], id)
		}
	}
	for _, ids := range w.in {
		slices.Sort(ids)
	}
	return s.Err()
}

// answer returns the ten that a way gives.
func (w *world) answer(q question, way int) ([]string, error) {
	in, out := w.names[q.category], []string(nil)
	switch way {
	case thrown:
		r, err := w.p.Recommend(context.Background(), recommend.Request{User: q.user, K: recommend.MaxK, TS: w.ts, Now: true})
		if err != nil {
			return nil, err
		}
		if len(r.Degraded) > 0 {
			return nil, fmt.Errorf("degraded: %v", r.Degraded)
		}
		for _, i := range r.Items {
			if len(out) < k && in[i.ID] {
				out = append(out, i.ID)
			}
		}
		return out, nil
	case sold:
		raw, _, err := w.h.Before(context.Background(), q.user, history.Open(w.ts), recommend.MaxRecent)
		for _, id := range w.order {
			if name := w.b.IDs[id]; len(out) < k && in[name] && !slices.Contains(raw, name) {
				out = append(out, name)
			}
		}
		return out, err
	}
	return w.ranked(q, way)
}

// ranked chooses the candidates and ranks them as recommend.Pipeline does.
func (w *world) ranked(q question, way int) ([]string, error) {
	ctx, b, in := context.Background(), w.b, w.in[q.category]
	raw, times, err := w.h.Before(ctx, q.user, history.Open(w.ts), recommend.MaxRecent)
	if err != nil {
		return nil, err
	}
	hist, seen := make([]int32, len(raw)), map[int32]bool{} // the bundle knows every item of these files
	for i, r := range raw {
		hist[i], _ = b.Lookup(r)
		seen[hist[i]] = true
	}
	uv, err := b.UserVector(ctx, hist)
	if err != nil {
		return nil, err
	}
	cooc := bundle.CoocHitsOf(hist, w.row)
	popular := w.state.Popular(w.ts, b.Stream.PopularWindowMS, b.ItemCount)
	var ids []int32
	chosen := map[int32]bool{}
	take := func(id int32, most int) {
		if _, ok := slices.BinarySearch(in, id); ok && !seen[id] && !chosen[id] && len(ids) < most {
			chosen[id] = true
			ids = append(ids, id)
		}
	}
	if way == every {
		for _, id := range in {
			take(id, len(in))
		}
	} else {
		for _, id := range popular {
			take(id, bundle.PopularTop)
		}
		for _, h := range cooc {
			take(h.ID, bundle.RankerRows)
		}
		top := vec.NewTop(map[int]int{sources: recommend.VectorTop, filled: bundle.RankerRows}[way])
		for _, id := range in {
			if !seen[id] {
				top.Push(vec.Hit{ID: id, Score: vec.Dot(uv, b.Vectors.Row(id))})
			}
		}
		for _, h := range top.Hits() {
			take(h.ID, bundle.RankerRows)
		}
	}
	var hits []vec.Hit
	for some := range slices.Chunk(ids, bundle.RankerRows) {
		recent := w.state.Recent(some, [2]int64{w.ts - b.Stream.PopularWindowMS, w.ts - bundle.RecentSpan}, w.ts)
		scores, err := b.Ranker.Rank(ctx, b.Features(some, hist, uv, bundle.BestScores(cooc), bundle.BestScores(bundle.PopularHitsOf(popular, bundle.PopularTop)), &bundle.Recency{
			TS: w.ts, Times: times, Row: w.row,
			Count: func(id int32) int { return recent[id].Counts[0] }, Recent: func(id int32) int { return recent[id].Counts[1] },
			First: func(id int32) (int64, bool) {
				first := min(recent[id].First, b.FirstTS[id])
				return first, first < w.ts
			}}))
		if err != nil {
			return nil, err
		}
		for i, s := range scores {
			hits = append(hits, vec.Hit{ID: some[i], Score: float64(s)})
		}
	}
	slices.SortFunc(hits, func(a, b vec.Hit) int { return cmp.Or(cmp.Compare(b.Score, a.Score), cmp.Compare(a.ID, b.ID)) })
	var out []string
	for _, h := range hits[:min(k, len(hits))] {
		out = append(out, b.IDs[h.ID])
	}
	return out, nil
}

func (w *world) row(id int32) []vec.Hit { return w.state.Row(id, w.ts, bundle.CoocWidth) }

// of returns the categories of a size, by name.
func (w *world) of(size [2]int) []string {
	var out []string
	for _, name := range slices.Sorted(maps.Keys(w.in)) {
		if n := len(w.in[name]); size[0] <= n && n <= size[1] {
			out = append(out, name)
		}
	}
	return out
}

func label(size [2]int) string {
	if size[1] == math.MaxInt {
		return fmt.Sprintf("%d or more", size[0])
	}
	return fmt.Sprintf("%d to %d", size[0], size[1])
}

func common(a, b []string) (n float64) {
	for _, x := range a {
		if slices.Contains(b, x) {
			n++
		}
	}
	return n
}

// same compares each way with the ranking of every item, and times it.
func (w *world) same() error {
	fmt.Print("\nOf the ten that come first when every item of the category is ranked, how many a way gives, then a request's p50 and p99 in ms, one after another:\n\n" +
		"| items of the category | categories | requests | 100 asked for, others thrown away | each source with the filter | the same, filled to 512 | every item ranked |\n|---|---:|---:|---|---|---|---|\n")
	r := rand.New(rand.NewPCG(306, 1))
	everybody := slices.Sorted(maps.Keys(w.bought))
	for _, size := range sizes {
		names := w.of(size)
		r.Shuffle(len(names), func(i, j int) { names[i], names[j] = names[j], names[i] })
		names = names[:min(most, len(names))]
		var qs []question
		for _, name := range names {
			var users []string
			for _, u := range everybody {
				if slices.ContainsFunc(w.in[name], func(id int32) bool { return w.bought[u][id] }) {
					users = append(users, u)
				}
			}
			r.Shuffle(len(users), func(i, j int) { users[i], users[j] = users[j], users[i] })
			users = users[:min(customers/2, len(users))]
			for len(users) < customers {
				users = append(users, everybody[r.IntN(len(everybody))])
			}
			for _, u := range users {
				qs = append(qs, question{user: u, category: name})
			}
		}
		var same [sold]float64
		var took [sold][]float64
		for round := range rounds + 1 { // the first warms up; the ways take turns
			for i, q := range qs {
				var got [sold][]string
				for t := range sold {
					way := (i + round + t) % sold
					start := time.Now()
					var err error
					if got[way], err = w.answer(q, way); err != nil {
						return err
					}
					if round > 0 {
						took[way] = append(took[way], time.Since(start).Seconds()*1000)
					}
				}
				for way := range got {
					same[way] += common(got[way], got[every])
				}
			}
		}
		fmt.Printf("| %s | %d | %d |", label(size), len(names), len(qs))
		for _, way := range []int{thrown, sources, filled, every} {
			slices.Sort(took[way])
			fmt.Printf(" **%.2f**, %.2f and %.2f |", k*same[way]/same[every], took[way][len(took[way])/2], took[way][len(took[way])*99/100])
		}
		fmt.Println()
	}
	return nil
}

// strangers counts what throwing away leaves a customer without a history.
func (w *world) strangers() error {
	fmt.Print("\nA customer without a history, who gets the best sellers of the category in plain order. With 100 asked for and the others thrown away:\n\n" +
		"| items of the category | categories | of the ten | categories with an empty page |\n|---|---:|---:|---:|\n")
	for _, size := range sizes {
		var same, want float64
		empty, names := 0, w.of(size)
		for _, name := range names {
			q := question{user: "nobody", category: name}
			ten, err := w.answer(q, sold)
			if err != nil {
				return err
			}
			got, err := w.answer(q, thrown)
			if err != nil {
				return err
			}
			if len(got) == 0 {
				empty++
			}
			same, want = same+common(got, ten), want+float64(len(ten))
		}
		fmt.Printf("| %s | %d | %.2f | %d |\n", label(size), len(names), k*same/want, empty)
	}
	return nil
}

// found counts, of the items new to customers with a history that they bought in
// the 28 days after the data, those in the ten of the item's categories.
func (w *world) found(later []dataset.Row) error {
	fmt.Printf("\nOf the items new to them that customers with a history bought in the 28 days after, on the page of the item's category, how many are in the ten, in percent, %d drawn for a size. In brackets how many a way has that each source with the filter lacks, and the other way round:\n\n"+
		"| items of the category | bought | 100 asked for, others thrown away | each source with the filter | the same, filled to 512 | every item ranked | best sellers of the category |\n|---|---:|---:|---:|---:|---:|---:|\n", judged)
	asked := map[purchase]bool{}
	bought := map[string][]question{}
	for _, r := range later {
		id, ok := w.b.Lookup(r.Item)
		if p := (purchase{r.User, id}); !ok || asked[p] || r.TS >= w.ts+(28*day).Milliseconds() {
			continue
		} else {
			asked[p] = true
		}
		raw, _, err := w.h.Before(context.Background(), r.User, w.ts, recommend.MaxRecent)
		if err != nil {
			return err
		}
		if len(raw) == 0 || slices.Contains(raw, r.Item) {
			continue
		}
		for name, in := range w.names {
			if in[r.Item] {
				bought[name] = append(bought[name], question{r.User, name, r.Item})
			}
		}
	}
	r := rand.New(rand.NewPCG(306, 2))
	for _, size := range sizes {
		var qs []question
		for _, name := range w.of(size) {
			qs = append(qs, bought[name]...)
		}
		fmt.Printf("| %s | %d |", label(size), len(qs))
		r.Shuffle(len(qs), func(i, j int) { qs[i], qs[j] = qs[j], qs[i] })
		qs = qs[:min(judged, len(qs))]
		var hits, more, less [ways]int
		for _, q := range qs {
			var hit [ways]bool
			for way := range ways {
				got, err := w.answer(q, way)
				if err != nil {
					return err
				}
				hit[way] = slices.Contains(got, q.item)
			}
			for way, h := range hit {
				if h {
					hits[way]++
				}
				if h && !hit[sources] {
					more[way]++
				}
				if !h && hit[sources] {
					less[way]++
				}
			}
		}
		for _, way := range []int{thrown, sources, filled, every, sold} {
			fmt.Printf(" **%.1f**", 100*float64(hits[way])/float64(len(qs)))
			if way != sources {
				fmt.Printf(" (%d, %d)", more[way], less[way])
			}
			fmt.Print(" |")
		}
		fmt.Println()
	}
	return nil
}

// scan times the nearest of a large category in a catalogue of a million items.
func scan() error {
	const items, dim, times = 1_000_000, 64, 100
	r := rand.New(rand.NewPCG(306, 3))
	data := make([]float32, items*dim)
	for i := range data {
		data[i] = r.Float32() - .5
	}
	m, err := vec.NewMatrix(dim, data)
	if err != nil {
		return err
	}
	fmt.Printf("\nThe %d nearest of a category alone, its items drawn from %d with random vectors of %d, on one core:\n\n| items of the category | p50 ms | p99 ms |\n|---:|---:|---:|\n", recommend.VectorTop, items, dim)
	for _, n := range []int{1000, 10_000, 100_000} {
		ids := r.Perm(items)[:n]
		slices.Sort(ids)
		var took []float64
		for i := range int32(times) {
			start := time.Now()
			top := vec.NewTop(recommend.VectorTop)
			for _, id := range ids {
				top.Push(vec.Hit{ID: int32(id), Score: vec.Dot(m.Row(i), m.Row(int32(id)))})
			}
			took = append(took, time.Since(start).Seconds()*1000)
		}
		slices.Sort(took)
		fmt.Printf("| %d | %.2f | %.2f |\n", n, took[times/2], took[times*99/100])
	}
	return nil
}
