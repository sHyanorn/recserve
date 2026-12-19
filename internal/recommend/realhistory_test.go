package recommend

import (
	"context"
	"os"
	"path/filepath"
	"slices"
	"testing"

	"github.com/sHyanorn/recserve/internal/dataset"
	"github.com/sHyanorn/recserve/internal/history"
)

// TestRealDataHistoryLimit runs when RECSERVE_DATA is set, on Video_Games.
// Its store, with no retention as
// by default, holds the train, valid and test splits, and the test split
// again at the times of the second round of loadgen -stream, the furthest
// the serving runs went. For a request at each valid and test event and at
// each event of that round, the latest MaxRecent events before it must be
// all its user's events before it: reading at most MaxRecent changes no
// request of the quality reads or the serving runs.
func TestRealDataHistoryLimit(t *testing.T) {
	skipUnlessVideoGames(t)
	data := os.Getenv("RECSERVE_DATA")
	if data == "" {
		t.Skip("RECSERVE_DATA not set")
	}
	const category = "Video_Games"
	var splits [3][]dataset.Row
	for i, name := range []string{"train", "valid", "test"} {
		rows, err := dataset.Read(filepath.Join(data, category+"."+name+".csv.gz"))
		if err != nil {
			t.Fatal(err)
		}
		splits[i] = rows
	}
	test := splits[2]
	// loadgen moves each round on by the time from the split's first row to its last plus 1 ms.
	shift := test[len(test)-1].TS - test[0].TS + 1
	second := make([]dataset.Row, len(test))
	for i, r := range test {
		second[i] = r
		second[i].TS += shift
	}
	requests := slices.Concat(splits[1], test, second)
	store := history.NewMemory(0)
	for _, rows := range [][]dataset.Row{splits[0], requests} {
		evs := make([]history.Event, len(rows))
		for i, r := range rows {
			evs[i] = history.Event{ID: history.EventID(r.User, r.Item, r.TS, dataset.Kind), User: r.User, Item: r.Item, TS: r.TS}
		}
		if err := store.Append(context.Background(), evs); err != nil {
			t.Fatal(err)
		}
	}
	longest := 0
	for _, r := range requests {
		all, err := store.Before(context.Background(), r.User, r.TS, 0)
		if err != nil {
			t.Fatal(err)
		}
		latest, err := store.Before(context.Background(), r.User, r.TS, MaxRecent)
		if err != nil {
			t.Fatal(err)
		}
		if !slices.Equal(latest, all) {
			t.Fatalf("user %s at %d has %d events before the request, more than %d", r.User, r.TS, len(all), MaxRecent)
		}
		longest = max(longest, len(all))
	}
	t.Logf("%s: %d requests, the longest history %d events", category, len(requests), longest)
}
