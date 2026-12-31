package recommend

import (
	"context"
	"encoding/hex"
	"fmt"
	"math/rand/v2"
	"slices"
	"testing"

	"github.com/sHyanorn/recserve/internal/fresh"
	"github.com/sHyanorn/recserve/internal/history"
)

// A user's list is the one they would get if they had bought only what stands
// beside other items in the orders of at least Crowd users before the request,
// by a plain count, and did so already when the bundle was built, and left the
// rest of their history out: all of it with a bundle that does not say. So no
// item that fewer have moves a list, whatever they bought with it (D420). Their own items are all there, and with
// "auto" an item that is read scores as it would then.
func TestAListReadsWhatEnoughUsersBought(t *testing.T) {
	ctx := context.Background()
	var some, nothing int
	strangerCases(t, func(p *Pipeline, r *rand.Rand, sold []fresh.Event) {
		p.Bundle.Own = make([]float32, nf+2)
		for i := range p.Bundle.Own {
			p.Bundle.Own[i] = r.Float32() - .5
		}
		gated := *p
		gated.readAll = false
		if r.IntN(2) == 0 {
			p.Bundle.Behind = make([]float32, p.Bundle.ItemCount+1)
			for i := range p.Bundle.Behind {
				p.Bundle.Behind[i] = float32(Crowd - 1 + r.IntN(2))
			}
		}
		for range 20 {
			user, ts := fmt.Sprint("u", r.IntN(5)), int64(1+r.IntN(110))
			raw, times, err := p.History.Before(ctx, user, ts, 0)
			if err != nil {
				t.Fatal(err)
			}
			behind := map[int32]map[uint32]bool{}
			for _, e := range sold {
				if a, b := e.Item, e.Prev[0]; a != b && e.TS < ts {
					for _, i := range []int32{a, b} {
						if behind[i] == nil {
							behind[i] = map[uint32]bool{}
						}
						behind[i][e.User] = true
					}
				}
			}
			var read []history.Event
			left := []string{"i3"}
			for n, item := range raw {
				id, ok := p.Bundle.Lookup(item)
				built := p.Bundle.Behind // which alone says it without the stream's state
				if ok && built != nil && built[id] >= Crowd && (p.Fresh == nil || len(behind[id]) >= Crowd) {
					read = append(read, history.Event{ID: uint64(n), User: user, Item: item, TS: times[n]})
				} else {
					left = append(left, item)
				}
			}
			q := *p // which reads the whole of what it finds
			q.History = storeWith(t, read...)
			req := Request{User: user, K: 1 + r.IntN(20), TS: ts, Exclude: left}
			want, err := q.Recommend(ctx, req)
			if err != nil {
				t.Fatal(err)
			}
			req.Exclude = left[:1]
			got, err := gated.Recommend(ctx, req)
			if err != nil {
				t.Fatal(err)
			}
			if !slices.Equal(got.Items, want.Items) || got.Ranking != want.Ranking {
				t.Fatalf("%+v, who has %v and is read by %d of them: %v by %s, want %v by %s", req, raw, len(read), got.Items, got.Ranking, want.Items, want.Ranking)
			}
			req.Own = req.K
			if got, err = gated.Recommend(ctx, req); err != nil {
				t.Fatal(err)
			}
			if own := naiveOwn(p.Bundle, raw, req.Exclude, req.Own); len(got.Items) < len(own) || !slices.Equal(got.Items[:len(own)], own) {
				t.Fatalf("%+v: %v, want the user's own items first, %v", req, got.Items, own)
			}
			req.K, req.Own, req.OwnAuto = MaxK, MaxK, true
			if want, err = q.Recommend(ctx, req); err != nil {
				t.Fatal(err)
			}
			if got, err = gated.Recommend(ctx, req); err != nil {
				t.Fatal(err)
			}
			for _, it := range want.Items {
				if i := slices.IndexFunc(got.Items, func(x Item) bool { return x.ID == it.ID }); got.Ranking == RankedByRanker && it.Own && got.Items[max(0, i)] != it {
					t.Fatalf("%+v: %v, want the own item %v as with what is read alone", req, got.Items, it)
				}
			}
			if len(read) == 0 && len(raw) > 0 {
				nothing++
			} else if len(left) > 1 && p.Fresh != nil {
				some++
			}
		}
	})
	if some < 200 || nothing < 200 {
		t.Errorf("%d users of whose history a part is read, %d of whom nothing is: the cases say little", some, nothing)
	}
}

// What one user orders beside an item that fewer than Crowd have moves no list
// of another who has it.
func TestOneUsersOrderMovesNoOtherList(t *testing.T) {
	ctx := context.Background()
	var asked int
	strangerCases(t, func(p *Pipeline, r *rand.Rand, sold []fresh.Event) {
		if p.Fresh == nil {
			return
		}
		// So that the state decides.
		p.readAll, p.Bundle.Behind = false, slices.Repeat([]float32{Crowd}, p.Bundle.ItemCount+1)
		half := int32(p.Bundle.ItemCount / 2) // the items up to it are bought by many, the others by four and by the one
		few := slices.DeleteFunc(sold, func(e fresh.Event) bool { return max(e.Item, e.Prev[0]) > half && e.User > 3 })
		moved := *p
		p.Fresh, moved.Fresh = fresh.New(p.Bundle.ItemCount), fresh.New(p.Bundle.ItemCount)
		p.Fresh.Add(few...)
		moved.Fresh.Add(few...)
		for i := half + 1; i < int32(p.Bundle.ItemCount); i++ { // before the window of every request
			moved.Fresh.Add(fresh.Event{Item: i, User: 99, TS: 0, Prev: []int32{i + 1, i + 1, i + 1}})
		}
		for user := range 5 {
			req := Request{User: fmt.Sprint("u", user), K: 20, TS: int64(21 + r.IntN(89))}
			want, err := p.Recommend(ctx, req)
			if err != nil {
				t.Fatal(err)
			}
			got, err := moved.Recommend(ctx, req)
			if err != nil || !slices.Equal(got.Items, want.Items) {
				t.Fatalf("%+v: %v, %v; want as without the order %v", req, got.Items, err, want.Items)
			}
			if got.Ranking == RankedByRanker {
				asked++
			}
		}
	})
	if asked < 50 {
		t.Errorf("the ranker made %d lists: the cases say little", asked)
	}
}

// A gateway does not find the answers that one of 0.6.0 left in a cache they
// share, since those read the whole history: for this request that one's key
// was the digest here, by commit 090592d.
func TestTheKeyIsNotThatOf060(t *testing.T) {
	p, err := randomPipeline(rand.New(rand.NewPCG(22, 22)), 10, 2)
	if err != nil {
		t.Fatal(err)
	}
	p.Fresh, p.FreshWindow = fresh.New(10), 7
	key := p.cacheKey(Request{User: "u0", K: 5, TS: 5}, []int32{1, 2}, []int64{3, 4}, none)
	if hex.EncodeToString(key[:]) == "b76588a6955d26ecd1919dcb753269e36bbf08365deb98f8042ea86e035ce689" {
		t.Error("the key is 0.6.0's")
	}
}
