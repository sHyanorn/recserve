package recommend

import (
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"fmt"
	"math/rand/v2"
	"slices"
	"testing"

	"github.com/sHyanorn/recserve/internal/bundle"
	"github.com/sHyanorn/recserve/internal/experiment"
	"github.com/sHyanorn/recserve/internal/fresh"
	"github.com/sHyanorn/recserve/internal/history"
	"github.com/sHyanorn/recserve/internal/vec"
)

// strangerCases calls visit with random pipelines over a ranker, half of
// them with a stream state over a window of 20, and the events of it.
func strangerCases(t *testing.T, visit func(p *Pipeline, r *rand.Rand, sold []fresh.Event)) {
	t.Helper()
	r := rand.New(rand.NewPCG(101, 0))
	for c := range 60 {
		p, err := randomPipeline(r, 5+r.IntN(40), 5)
		if err != nil {
			t.Fatal(err)
		}
		p.rankWith = linearRanker
		var sold []fresh.Event
		if c%2 == 0 {
			for range 100 {
				sold = append(sold, fresh.Event{Item: int32(1 + r.IntN(p.Bundle.ItemCount)), TS: int64(r.IntN(100)), Prev: []int32{int32(1 + r.IntN(p.Bundle.ItemCount))}})
			}
			p.Fresh, p.FreshWindow = fresh.New(p.Bundle.ItemCount), 20
			p.Fresh.Add(sold...)
		}
		visit(p, r, sold)
	}
}

// The answers to users with a history, one event or many, are byte for byte
// those of commit 8e3ec63, before a user without one got the best sellers in
// plain order.
func TestKnownUsersAnswerAsBefore(t *testing.T) {
	h := sha256.New()
	var few, answers int
	strangerCases(t, func(p *Pipeline, r *rand.Rand, _ []fresh.Event) {
		ctx := context.Background()
		for u := range 5 {
			for range 6 {
				user, ts := fmt.Sprint("u", u), int64(20+r.IntN(90))
				if r.IntN(2) == 0 { // a user of one or two events
					user = fmt.Sprint("few", u)
					if err := p.History.Append(ctx, []history.Event{{ID: 1, User: user, Item: fmt.Sprint("i", 1+u), TS: 5}, {ID: 2, User: user, Item: fmt.Sprint("i", 2+u), TS: 50}}); err != nil {
						t.Fatal(err)
					}
				}
				hist, err := p.History.Before(ctx, user, ts, 0)
				if err != nil {
					t.Fatal(err)
				}
				known := len(internalIDs(p.Bundle, hist))
				if known == 0 {
					continue
				}
				if known <= 2 {
					few++
				}
				resp, err := p.Recommend(ctx, Request{User: user, K: 1 + r.IntN(20), Own: 0, TS: ts, Exclude: []string{"i3"}})
				if err != nil {
					t.Fatal(err)
				}
				body, err := json.Marshal(resp)
				if err != nil {
					t.Fatal(err)
				}
				h.Write(append(body, '\n'))
				answers++
			}
		}
	})
	const recorded = "46c66dab04331cae402538ed3381c66197b37e8a56ac35c680b46690cae17e1d"
	if got := hex.EncodeToString(h.Sum(nil)); got != recorded || few < 100 {
		t.Errorf("%d answers, %d of them to users with one or two events: SHA-256 %s, want %s", answers, few, got, recorded)
	}
}

// A user without a history gets the best sellers in plain order, as a plain
// count of the window's events gives them, or the bundle's list without a
// stream state or an event in the window: no ranker and no MMR orders them,
// in no arm, and the answer says so. The same holds for one whose items the
// bundle does not know.
func TestStrangerGetsTheBestSellers(t *testing.T) {
	var reordered int
	strangerCases(t, func(p *Pipeline, r *rand.Rand, sold []fresh.Event) {
		ctx := context.Background()
		b := p.Bundle
		if err := p.History.Append(ctx, []history.Event{{ID: 1, User: "elsewhere", Item: "unknown", TS: 5}}); err != nil {
			t.Fatal(err)
		}
		for i := range 10 {
			ts := int64(1 + r.IntN(110))
			n := make([]int, len(b.IDs))
			for _, e := range sold {
				if ts-20 <= e.TS && e.TS < ts {
					n[e.Item]++
				}
			}
			var best []int32
			for most := slices.Max(n); most > 0; most-- {
				for id, k := range n {
					if k == most {
						best = append(best, int32(id))
					}
				}
			}
			empty := p.Fresh != nil && len(best) == 0
			if len(best) == 0 {
				best = b.Popular
			}
			exclude := []string{b.IDs[1+r.IntN(b.ItemCount)], "nothing"}
			k := 1 + r.IntN(20)
			want := []Item{}
			for rank, id := range best {
				if len(want) < k && b.IDs[id] != exclude[0] && !slices.ContainsFunc(want, func(it Item) bool { return it.ID == b.IDs[id] }) {
					want = append(want, Item{ID: b.IDs[id], Score: 1 / float64(rank+1)})
				}
			}
			req := Request{User: []string{"nobody", "elsewhere"}[i%2], K: k, Own: r.IntN(k + 1), TS: ts, Exclude: exclude, Arm: experiment.Arm{Name: "a", Mode: []experiment.Mode{experiment.Ranker, experiment.Retrieval}[i/5]}}
			resp, err := p.Recommend(ctx, req)
			if err != nil {
				t.Fatal(err)
			}
			if !slices.Equal(resp.Items, want) || resp.Ranking != RankedByRetrieval || resp.Coverage != nil || slices.Contains(resp.Degraded, StreamWindowEmpty) != empty {
				t.Fatalf("%+v: %+v, want %v by retrieval, the window empty %v", req, resp, want, empty)
			}
			if hits := mmr(b.Vectors, b.InvNorms, p.retrievalScores([][]vec.Hit{bundle.PopularHitsOf(best)}, nil, nil), k, MMRLambda); len(hits) > 1 && b.IDs[hits[1].ID] != want[min(1, len(want)-1)].ID {
				reordered++
			}
		}
	})
	if reordered < 50 {
		t.Errorf("MMR orders %d of the lists another way, want enough to show it did not run", reordered)
	}
}
