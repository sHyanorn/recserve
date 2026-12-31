package recommend

import (
	"context"
	"fmt"
	"math/rand/v2"
	"os"
	"path/filepath"
	"reflect"
	"slices"
	"sync"
	"testing"

	"github.com/sHyanorn/recserve/internal/bundle"
	"github.com/sHyanorn/recserve/internal/experiment"
	"github.com/sHyanorn/recserve/internal/fresh"
	"github.com/sHyanorn/recserve/internal/history"
	"github.com/sHyanorn/recserve/internal/onnx"
	"github.com/sHyanorn/recserve/internal/onnx/onnxtest"
	"github.com/sHyanorn/recserve/internal/shard"
	"github.com/sHyanorn/recserve/internal/vec"
)

// scanned searches a shard by computing the inner product of every row, as
// shard.Part did before D211.
type scanned struct {
	cfg shard.Config
	m   vec.Matrix
}

func (s scanned) Config() shard.Config { return s.cfg }

func (s scanned) Search(_ context.Context, i int, q []float32, k int, seen map[int32]bool) ([]vec.Hit, error) {
	return s.m.TopK(q, k, func(id int32) bool { return shard.Of(id, s.cfg.Shards) != i || seen[id] || isZero(s.m.Row(id)) }), nil
}

// plain returns p with its vectors scanned and the model of its ranker run by
// ONNX Runtime, as every version before D210 and D211 answered.
func plain(t *testing.T, p *Pipeline, model []byte) *Pipeline {
	t.Helper()
	rk, err := onnx.NewRanker(onnxtest.WithIdleNode(model), len(p.Bundle.RankerFeatures), bundle.RankerRows)
	if err != nil {
		t.Fatal(err)
	}
	t.Cleanup(func() {
		if err := rk.Close(); err != nil {
			t.Error(err)
		}
	})
	q := whole(New(p.Bundle, p.History, scanned{p.Shards.Config(), p.Bundle.Vectors}))
	q.Fresh, q.rankWith = p.Fresh, rk
	return q
}

// sameAnswers asks p and q the same n random requests at times in [from, to),
// from several callers at once, and requires the same answers in every bit.
// The users may be unknown, the items and exclusions too. add, called all the
// while, adds events at to or later.
func sameAnswers(t *testing.T, seed uint64, p, q *Pipeline, users []string, from, to int64, n int, add func(r *rand.Rand)) {
	t.Helper()
	const callers = 4
	var ranked, own, degraded [callers]int
	var asking, adding sync.WaitGroup
	stop := make(chan struct{})
	adding.Go(func() {
		for r := rand.New(rand.NewPCG(seed, callers)); ; {
			select {
			case <-stop:
				return
			default:
				add(r)
			}
		}
	})
	for c := range callers {
		asking.Go(func() {
			r := rand.New(rand.NewPCG(seed, uint64(c)))
			some := func(most int) []string {
				var out []string
				for range r.IntN(most) {
					id := "unknown"
					if i := r.IntN(p.Bundle.ItemCount + 1); i > 0 {
						id = p.Bundle.IDs[i]
					}
					out = append(out, id)
				}
				return out
			}
			for range n / callers {
				req := Request{User: users[r.IntN(len(users))], K: 1 + r.IntN(MaxK), TS: from + r.Int64N(to-from), Exclude: some(20), Recent: some(5)}
				req.Own, req.OwnAuto = r.IntN(req.K+1), r.IntN(2) == 0
				if r.IntN(10) == 0 {
					req.Arm.Mode = experiment.Retrieval
				}
				got, err := p.Recommend(context.Background(), req)
				if err != nil {
					t.Error(err)
					return
				}
				want, err := q.Recommend(context.Background(), req)
				if err != nil {
					t.Error(err)
					return
				}
				if !reflect.DeepEqual(got, want) {
					t.Errorf("%+v:\n got %+v\nwant %+v", req, got, want)
					return
				}
				if got.Ranking == RankedByRanker {
					ranked[c]++
				}
				if len(got.Items) > 0 && got.Items[0].Own {
					own[c]++
				}
				if len(got.Degraded) > 0 {
					degraded[c]++
				}
			}
		})
	}
	asking.Wait()
	close(stop)
	adding.Wait()
	sum := func(x [callers]int) (s int) {
		for _, v := range x {
			s += v
		}
		return s
	}
	t.Logf("%d requests, %d ranked, %d with own items first, %d degraded: the same answers", n, sum(ranked), sum(own), sum(degraded))
	if sum(ranked) < n/3 || sum(own) < n/10 {
		t.Errorf("%d of %d requests ranked, %d with own items first: too few to tell", sum(ranked), n, sum(own))
	}
}

// The shards' search and the ranker's trees answer as a scan and ONNX Runtime
// do, to the bit (D210, D211), on items whose small whole numbers give many
// equal scores, while events come.
func TestSameAnswersAsScanAndONNXRuntime(t *testing.T) {
	if err := onnx.Init(onnxtest.Lib(t)); err != nil {
		t.Fatal(err)
	}
	model := onnxtest.Model(t, "stream_ranker.onnx")
	r := rand.New(rand.NewPCG(209, 210))
	for c := range 5 {
		const customers, end = 40, 110
		p, err := randomPipeline(r, 300+r.IntN(1500), customers)
		if err != nil {
			t.Fatal(err)
		}
		b := p.Bundle
		b.Stream = &bundle.Stream{PopularWindowMS: 30}
		b.RankerFeatures = slices.Concat(bundle.RankerFeatures, bundle.RecencyFeatures)
		if b.Ranker, err = onnx.NewRanker(model, len(b.RankerFeatures), bundle.RankerRows); err != nil {
			t.Fatal(err)
		}
		b.Own = make([]float32, len(b.RankerFeatures)+2)
		for i := range b.Own {
			b.Own[i] = float32(r.NormFloat64() / 4)
		}
		event := func(r *rand.Rand, ts int64) fresh.Event {
			e := fresh.Event{Item: int32(1 + r.IntN(b.ItemCount)), User: r.Uint32N(customers), TS: ts}
			for range r.IntN(fresh.PairSpan + 1) {
				e.Prev = append(e.Prev, int32(1+r.IntN(b.ItemCount)))
			}
			return e
		}
		p.Fresh = fresh.NewLive(b.ItemCount)
		for range 4000 {
			p.Fresh.Add(event(r, r.Int64N(end)))
		}
		users := []string{"nobody"}
		for u := range customers {
			users = append(users, fmt.Sprint("u", u))
		}
		sameAnswers(t, uint64(c), p, plain(t, p, model), users, 0, end, 400, func(r *rand.Rand) {
			e := event(r, end+r.Int64N(end))
			p.Fresh.Add(e)
			if err := p.History.Append(context.Background(), []history.Event{{ID: r.Uint64(), User: fmt.Sprint("u", e.User), Item: b.IDs[e.Item], TS: e.TS}}); err != nil {
				t.Error(err)
			}
		})
		if err := b.Close(); err != nil {
			t.Error(err)
		}
	}
}

// The same on the bundle in RECSERVE_BUNDLE, which has a ranker, and the
// train and valid splits of RECSERVE_DATA, at times in the valid split.
func TestRealDataSameAnswers(t *testing.T) {
	rd := loadRealData(t)
	b := rd.bundle
	if b.Ranker == nil {
		t.Skip("the bundle has no ranker")
	}
	model, err := os.ReadFile(filepath.Join(rd.dir, "ranker.onnx"))
	if err != nil {
		t.Fatal(err)
	}
	p := newPipeline(t, b, rd.store)
	feed := fresh.NewFeed(0)
	if b.Stream != nil {
		feed.Add(historyEvents(rd.train)...)
		var release func()
		p.Fresh, release = feed.State(b.ModelVersion, b.ItemCount, b.Lookup)
		defer release()
	}
	users := []string{"nobody"}
	from := rd.first
	for _, e := range rd.valid {
		users, from = append(users, e.User), min(from, e.TS)
	}
	sameAnswers(t, 1, p, plain(t, p, model), users, from, rd.first, 4000, func(r *rand.Rand) {
		item, user, ts := b.IDs[1+r.IntN(b.ItemCount)], users[r.IntN(len(users))], rd.first+r.Int64N(1e9)
		e := history.Event{ID: history.EventID(user, item, ts), User: user, Item: item, TS: ts}
		if err := rd.store.Append(context.Background(), []history.Event{e}); err != nil {
			t.Error(err)
		}
		if b.Stream != nil {
			feed.Add(e)
		}
	})
}
