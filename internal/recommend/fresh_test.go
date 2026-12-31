package recommend

import (
	"bufio"
	"bytes"
	"context"
	"encoding/json"
	"fmt"
	"math"
	"math/rand/v2"
	"slices"
	"strings"
	"testing"
	"time"

	"github.com/sHyanorn/recserve/internal/bundle"
	"github.com/sHyanorn/recserve/internal/bundle/bundletest"
	"github.com/sHyanorn/recserve/internal/dataset"
	"github.com/sHyanorn/recserve/internal/fresh"
	"github.com/sHyanorn/recserve/internal/history"
	"github.com/sHyanorn/recserve/internal/onnx/onnxtest"
	"github.com/sHyanorn/recserve/internal/vec"
)

// With the stream's state, the popular items are those of the window
// before the request time and the co-occurring items those of the pairs
// made before it; S1's pipeline keeps the bundle's co-occurrence table.
func TestFreshSources(t *testing.T) {
	const n = 6
	ids := []string{"", "i1", "i2", "i3", "i4", "i5", "i6"}
	cooc := make([]int32, (n+1)*bundle.CoocWidth)
	cooc[1*bundle.CoocWidth] = 3
	b := bundle.New(bundle.Manifest{ModelVersion: "t", ItemCount: n, Dim: 1, MaxSeqLen: 5}, ids, matrix(t, 1, make([]float32, n+1)), cooc, bundletest.Counts(cooc), []int32{2})
	s := fresh.New(n)
	for user := range uint32(Sellers) {
		s.Add(fresh.Event{Item: 4, User: user, TS: 10}, fresh.Event{Item: 5, User: user, TS: 20})
	}
	s.Add(fresh.Event{Item: 6, TS: 30, Prev: []int32{1}})
	p := &Pipeline{Bundle: b, Fresh: s, FreshWindow: 15}
	ctx := context.Background()
	hits := func(h []vec.Hit, err error) []vec.Hit {
		t.Helper()
		if err != nil {
			t.Fatal(err)
		}
		return h
	}
	if got, want := hits(p.popular(ctx, 31, nil)), []vec.Hit{{ID: 5, Score: 1}, {ID: 2, Score: 0.5}}; !slices.Equal(got, want) {
		t.Errorf("popular at 31 over 15 = %v, want %v (item 4 at 10 is outside, and item 6 has one customer), then the bundle's", got, want)
	}
	if got, want := hits(p.cooc(ctx, 31, []int32{1})), []vec.Hit{{ID: 6, Score: math.Log1p(1)}}; !slices.Equal(got, want) {
		t.Errorf("co-occurrence of 1 at 31 = %v, want %v", got, want)
	}
	if got := hits(p.cooc(ctx, 30, []int32{1})); len(got) != 0 {
		t.Errorf("co-occurrence of 1 at 30 = %v, want none: the pair is made at 30", got)
	}
	p.bundleCooc = true
	if got, want := hits(p.cooc(ctx, 31, []int32{1})), []vec.Hit{{ID: 3, Score: math.Log1p(bundle.CoocWidth)}}; !slices.Equal(got, want) {
		t.Errorf("S1's co-occurrence of 1 = %v, want the bundle's %v", got, want)
	}
	p.Fresh = nil
	if got, want := hits(p.popular(ctx, 31, nil)), []vec.Hit{{ID: 2, Score: 1}}; !slices.Equal(got, want) {
		t.Errorf("popular without the state = %v, want the bundle's %v", got, want)
	}
}

// With the stream's state, a popular source that fails is reported as
// failed, and the bundle's popular list does not stand in for it: that is
// only for a window that holds no event (SPEC §5).
func TestFreshPopularErrorIsNotAnEmptyWindow(t *testing.T) {
	b := bundle.New(bundle.Manifest{ModelVersion: "t", ItemCount: 2, Dim: 1, MaxSeqLen: 5}, []string{"", "i1", "i2"}, matrix(t, 1, []float32{0, 1, 1}), make([]int32, 3*bundle.CoocWidth), bundletest.Counts(make([]int32, 3*bundle.CoocWidth)), []int32{2})
	p := newPipeline(t, b, history.NewMemory(0))
	p.Fresh, p.FreshWindow = fresh.New(2), 15
	p.Fresh.Add(fresh.Event{Item: 1, TS: 10})
	p.stall = (&fault{faults: []stageFault{{stagePopular, -1, false}}}).stall
	resp, err := p.Recommend(context.Background(), Request{User: "u", K: 5, TS: 20})
	if err != nil {
		t.Fatal(err)
	}
	if !slices.Equal(resp.Degraded, []string{PopularError}) || len(resp.Items) != 0 {
		t.Fatalf("items %v, degraded %v; want none, [%s]", resp.Items, resp.Degraded, PopularError)
	}
}

// Property 1 with the stream's state: a pipeline whose state holds every
// event answers a request as one whose state holds only the events before
// the request's time. The requests are at the events' own times, among
// many events at one time, and the check fails unless those events change
// the popular items read just after them for most requests.
func TestFreshPointInTime(t *testing.T) {
	r := rand.New(rand.NewPCG(21, 21))
	p, err := randomPipeline(r, 40, 15)
	if err != nil {
		t.Fatal(err)
	}
	ctx := context.Background()
	h := p.History.(*history.Memory)
	var rows []dataset.Row
	for u := range 15 {
		user, prev := fmt.Sprint("u", u), 0
		for ts := range int64(101) { // the user's events at ts are those before ts + 1 and not before ts
			items, _, err := h.Before(ctx, user, ts+1, 0)
			if err != nil {
				t.Fatal(err)
			}
			for _, it := range items[prev:] {
				rows = append(rows, dataset.Row{User: user, Item: it, TS: ts})
			}
			prev = len(items)
		}
	}
	events, err := fresh.Events(ctx, h, p.Bundle.Lookup, rows)
	if err != nil {
		t.Fatal(err)
	}
	all := fresh.New(p.Bundle.ItemCount)
	all.Add(events...)
	full := *p
	// A ranker that reads the sources' scores, so their order counts.
	full.Fresh, full.FreshWindow, full.rankWith = all, 20, linearRanker
	var differ int
	for range 150 {
		e := rows[r.IntN(len(rows))]
		before := fresh.New(p.Bundle.ItemCount)
		for _, ev := range events {
			if ev.TS < e.TS {
				before.Add(ev)
			}
		}
		prefix := full
		prefix.Fresh = before
		req := Request{User: e.User, K: 20, TS: e.TS}
		got, err := full.Recommend(ctx, req)
		if err != nil {
			t.Fatal(err)
		}
		want, err := prefix.Recommend(ctx, req)
		if err != nil {
			t.Fatal(err)
		}
		if !slices.Equal(got.Items, want.Items) {
			t.Fatalf("%+v: with every event %v, with those before it %v", req, got.Items, want.Items)
		}
		if !slices.Equal(all.Popular(e.TS, 20, bundle.PopularTop), all.Popular(e.TS+1, 20, bundle.PopularTop)) {
			differ++
		}
	}
	if differ < 100 {
		t.Fatalf("the events at a request's time change the popular items just after it for %d of 150 requests", differ)
	}
}

// With the stream's state the cache key holds the request time and the
// window, which the response depends on; without it, it does not.
func TestFreshCacheKey(t *testing.T) {
	p, err := randomPipeline(rand.New(rand.NewPCG(22, 22)), 10, 2)
	if err != nil {
		t.Fatal(err)
	}
	hist, times := []int32{1, 2}, []int64{3, 4}
	at := func(ts int64) Request { return Request{User: "u0", K: 5, TS: ts} }
	if p.cacheKey(at(5), hist, times, none) != p.cacheKey(at(6), hist, times, none) {
		t.Error("without the state, the key depends on the request time")
	}
	p.Fresh, p.FreshWindow = fresh.New(10), 7
	k := p.cacheKey(at(5), hist, times, none)
	if k == p.cacheKey(at(6), hist, times, none) {
		t.Error("with the state, two request times give one key")
	}
	p.FreshWindow = 8
	if k == p.cacheKey(at(5), hist, times, none) {
		t.Error("with the state, two windows give one key")
	}
}

// A bundle with a stream window reads the state over its own window, not
// FreshWindow, and its ranker over the recency features gets each
// candidate's window count, age in days and count of the last three days at the request's time. Without
// the state, the pipeline refuses the bundle.
func TestFreshStreamBundle(t *testing.T) {
	const n, day = 4, 86_400_000
	m := bundle.Manifest{ModelVersion: "s", ItemCount: n, Dim: 1, MaxSeqLen: 5, Stream: &bundle.Stream{PopularWindowMS: 2 * day},
		RankerFeatures: slices.Concat(bundle.RankerFeatures, bundle.RecencyFeatures)}
	b := bundle.New(m, []string{"", "i1", "i2", "i3", "i4"}, matrix(t, 1, []float32{0, 0, 1, 1, 1}), nil, nil, []int32{1})
	s := fresh.New(n)
	s.Add(fresh.Event{Item: 2, TS: day}, fresh.Event{Item: 3, TS: 5 * day}, fresh.Event{Item: 4, TS: 10 * day})
	for user := range uint32(Sellers) {
		s.Add(fresh.Event{Item: 3, User: user, TS: 9 * day})
	}
	var got []float32
	// The user's one item has no vector, so no shard is searched.
	p := whole(New(b, storeWith(t, history.Event{ID: 1, User: "u", Item: "i1", TS: day}), nil))
	p.Fresh, p.FreshWindow = s, 100*day
	p.rankWith = rankFunc(func(_ context.Context, x []float32) ([]float32, error) {
		got = slices.Clone(x)
		return make([]float32, len(x)/len(m.RankerFeatures)), nil
	})
	resp, err := p.Recommend(context.Background(), Request{User: "u", K: 5, TS: 10 * day})
	if err != nil {
		t.Fatal(err)
	}
	// Over two days before day 10, item 3 alone, by five customers; its first event is on day 5. Nothing was bought with item 1, which has no vector.
	if len(resp.Items) != 1 || resp.Items[0].ID != "i3" || len(got) != 11 {
		t.Fatalf("items %v, ranker input %v; want item 3 alone", resp.Items, got)
	}
	if want := []float32{float32(math.Log1p(Sellers)), float32(math.Log1p(5)), 0, 0, float32(math.Log1p(Sellers))}; !slices.Equal(got[6:], want) {
		t.Errorf("recency features %v, want %v", got[6:], want)
	}
	p.Fresh = nil
	if _, err := p.Recommend(context.Background(), Request{User: "u", K: 5, TS: 10 * day}); err == nil || !strings.Contains(err.Error(), "stream state") {
		t.Errorf("without the state: %v", err)
	}
}

// The ranker gets the counts of one moment, however many events come while a
// request reads them (D179): each item has one event a round, so at any moment
// no item is more than one ahead of another.
func TestFreshCountsOfOneMoment(t *testing.T) {
	const day = 86_400_000
	b := streamBundle(t)
	s := fresh.NewLive(b.ItemCount)
	r := rand.New(rand.NewPCG(1, 0))
	var evs []fresh.Event
	for range 2000 {
		for _, i := range r.Perm(b.ItemCount) {
			evs = append(evs, fresh.Event{Item: int32(i + 1), TS: day})
		}
	}
	s.Add(evs[:b.ItemCount]...)
	p := newPipeline(t, b, storeWith(t, history.Event{ID: 1, User: "u", Item: "item1", TS: day}))
	p.Fresh = s
	p.rankWith = rankFunc(func(_ context.Context, x []float32) ([]float32, error) {
		var counts []float64 // window_count and recent_count, whose spans both hold every event
		for row := range slices.Chunk(x, len(b.RankerFeatures)) {
			for _, name := range []string{"window_count", "recent_count"} {
				counts = append(counts, math.Round(math.Expm1(float64(row[slices.Index(b.RankerFeatures, name)]))))
			}
		}
		if len(counts) < 2 || slices.Max(counts)-slices.Min(counts) > 1 {
			t.Errorf("events of the candidates %v, which no moment had", counts)
		}
		return make([]float32, len(counts)/2), nil
	})
	stop, done := make(chan struct{}), make(chan struct{})
	go func() { // adds rounds until the last request is answered, so that every one meets some
		defer close(done)
		for n := b.ItemCount; ; n = (n + b.ItemCount) % len(evs) {
			select {
			case <-stop:
				return
			default:
				s.Add(evs[n : n+b.ItemCount]...)
			}
		}
	}()
	for n := 0; n < 200 && !t.Failed(); n++ {
		if _, err := p.Recommend(context.Background(), Request{User: "u", K: 5, TS: 2 * day}); err != nil {
			t.Error(err)
		}
	}
	close(stop)
	<-done
}

// A request's features from the stream state, window_count and item_age
// among them, are those build.py gives stream_golden.jsonl's cases from the
// same events, some at ts − w, ts − 1 and ts (D060). Those of a gateway
// with a retention R of 7 days, whose histories, pairs and rows hold only
// the events from day 3 for the cases at day 10, are those build.py gives
// with that retention, stream_retention_golden.jsonl's (D081, amended):
// user a's history leaves out its events at days 1 and 2, its event at day
// 9 pairs only with those from day 2, and b's row of item 1 leaves out the
// pair at day 2. Item 1's first event, at day 1, is more than R before the
// cases. Only popular_score is another one: build.py teaches it by the events of
// the window, and a request reads the customers' list (D421).
func TestFreshFeaturesMatchBuild(t *testing.T) {
	b := streamBundle(t)
	same := slices.DeleteFunc(slices.Clone(b.RankerFeatures), func(name string) bool { return name == "popular_score" })
	evs := events(onnxtest.StreamEvents)
	every, err := streamState(b, storeWith(t, evs...), onnxtest.StreamEvents)
	if err != nil {
		t.Fatal(err)
	}
	t.Run("every event", func(t *testing.T) {
		checkFeaturesMatchBuild(t, b, every, "stream_golden.jsonl", caseHistory(t, b), same...)
	})
	t.Run("retention of 7 days", func(t *testing.T) {
		r := onnxtest.RetentionDays * 24 * time.Hour
		feed, store := fresh.NewFeed(r), history.NewMemory(r)
		evs := events(onnxtest.RetentionEvents)
		feed.Add(evs...)
		if err := store.Append(context.Background(), evs); err != nil {
			t.Fatal(err)
		}
		s, release := feed.State("s", b.ItemCount, b.Lookup)
		defer release()
		checkFeaturesMatchBuild(t, b, s, "stream_retention_golden.jsonl", func(n int, _ []int32) (history.Store, string) {
			return store, onnxtest.RetentionUsers[n]
		}, same...)
	})
}

// events returns rows as the history store keeps them.
func events(rows []dataset.Row) []history.Event {
	var evs []history.Event
	for _, r := range rows {
		evs = append(evs, history.Event{ID: history.EventID(r.User, r.Item, r.TS), User: r.User, Item: r.Item, TS: r.TS})
	}
	return evs
}

// caseHistory gives a golden case a store that holds its history, as the
// events of user u, and u.
func caseHistory(t *testing.T, b *bundle.Bundle) func(int, []int32) (history.Store, string) {
	return func(_ int, ids []int32) (history.Store, string) {
		var hist []history.Event
		for i, id := range ids {
			hist = append(hist, history.Event{ID: uint64(i + 1), User: "u", Item: b.IDs[id], TS: int64(i + 1)})
		}
		return storeWith(t, hist...), "u"
	}
}

// A gateway restarted with a retention reads back part of the events, here
// those from day 3, so its state lacks the first events of items 1 and 3,
// at days 1 and 2. With each item's first event time in the data its bundle
// was built on (first_ts.npy), the events before the cases or before day 5,
// whose first events of items 4 and 8 are then only in the state, the
// features of an item's own events are still build.py's (D081, amended).
func TestFreshItemAgeAfterRestart(t *testing.T) {
	const day = 86_400_000
	feed := fresh.NewFeed(8 * 24 * time.Hour)
	for _, e := range events(onnxtest.StreamEvents) {
		if e.TS >= 3*day {
			feed.Add(e)
		}
	}
	for name, end := range map[string]int64{"bundle data before the cases": onnxtest.StreamTS, "bundle data before day 5": 5 * day} {
		t.Run(name, func(t *testing.T) {
			b := streamBundle(t)
			b.FirstTS = onnxtest.StreamFirstTS()
			for i, ts := range b.FirstTS {
				if ts >= end {
					b.FirstTS[i] = math.MaxInt64
				}
			}
			s, release := feed.State("s", b.ItemCount, b.Lookup)
			defer release()
			checkFeaturesMatchBuild(t, b, s, "stream_golden.jsonl", caseHistory(t, b), "window_count", "item_age", "recent_count")
		})
	}
}

// streamBundle returns a bundle over mean.onnx's items whose ranker takes
// the recency features, with stream_golden.jsonl's window.
func streamBundle(t *testing.T) *bundle.Bundle {
	t.Helper()
	m := bundle.Manifest{ModelVersion: "s", ItemCount: onnxtest.MeanItems, Dim: onnxtest.MeanDim, MaxSeqLen: 50,
		Stream: &bundle.Stream{PopularWindowMS: 7 * 86_400_000}, RankerFeatures: slices.Concat(bundle.RankerFeatures, bundle.RecencyFeatures)}
	ids := []string{""}
	for i := 1; i <= onnxtest.MeanItems; i++ {
		ids = append(ids, fmt.Sprint("item", i))
	}
	return bundle.New(m, ids, matrix(t, onnxtest.MeanDim, onnxtest.MeanVectors()), nil, nil, nil)
}

// checkFeaturesMatchBuild requires the named features, or all of them if
// none is named, of the cases of onnxtest's golden file, served by b from s,
// to be build.py's. Case n is a request of the user that request gives for
// it and its history, with the store it gives.
func checkFeaturesMatchBuild(t *testing.T, b *bundle.Bundle, s *fresh.State, golden string, request func(n int, ids []int32) (history.Store, string), names ...string) {
	t.Helper()
	cols := len(b.RankerFeatures)
	sc := bufio.NewScanner(bytes.NewReader(onnxtest.Model(t, golden)))
	for n := 0; sc.Scan(); n++ {
		var c struct {
			History    []int32
			TS         int64
			Candidates []int32
			Features   [][]float64
		}
		if err := json.Unmarshal(sc.Bytes(), &c); err != nil {
			t.Fatal(err)
		}
		store, user := request(n, c.History)
		var got []float32
		p := newPipeline(t, b, store)
		p.Fresh = s
		p.rankWith = rankFunc(func(_ context.Context, x []float32) ([]float32, error) {
			got = slices.Clone(x)
			return make([]float32, len(x)/cols), nil
		})
		if _, err := p.Recommend(context.Background(), Request{User: user, K: 10, TS: c.TS}); err != nil {
			t.Fatal(err)
		}
		if len(got) != len(c.Candidates)*cols {
			t.Fatalf("case %d: %d features, want %d for candidates %v", n, len(got), len(c.Candidates)*cols, c.Candidates)
		}
		for i, row := range c.Features {
			for j, want := range row {
				if len(names) > 0 && !slices.Contains(names, b.RankerFeatures[j]) {
					continue
				}
				if g := got[i*cols+j]; !(math.Abs(float64(g)-want) <= bundle.FeatureTolerance) {
					t.Errorf("case %d: %s of candidate %d is %g, build.py's %g", n, b.RankerFeatures[j], c.Candidates[i], g, want)
				}
			}
		}
	}
	if err := sc.Err(); err != nil {
		t.Fatal(err)
	}
}

// TestRealDataStreamGolden checks the stream inputs of the golden cases of
// the bundle at RECSERVE_BUNDLE, if it names a stream window, against the
// stream state of the train and valid splits (D060 point 3), which hold
// every event before the cases' time of a bundle trained on valid.
func TestRealDataStreamGolden(t *testing.T) {
	rd := loadRealData(t)
	if rd.bundle.Stream == nil {
		t.Skip("the bundle names no stream window")
	}
	s, err := streamState(rd.bundle, rd.store, rd.train)
	if err != nil {
		t.Fatal(err)
	}
	if err := rd.bundle.CheckStreamGolden(s); err != nil {
		t.Fatal(err)
	}
}
