package main

import (
	"log/slog"
	"strings"
	"testing"
	"time"

	"github.com/twmb/franz-go/pkg/kfake"

	"github.com/sHyanorn/recserve/internal/events"
)

// -purchases counts in milliseconds, as deploy/weekly.sh gives it.
func TestPurchasesSinceATimeInMilliseconds(t *testing.T) {
	cluster, err := kfake.NewCluster(kfake.NumBrokers(1), kfake.SeedTopics(1, events.Topic))
	if err != nil {
		t.Fatal(err)
	}
	defer cluster.Close()
	k, err := events.NewKafka(cluster.ListenAddrs(), events.Topic, time.Second)
	if err != nil {
		t.Fatal(err)
	}
	defer k.Close()
	if err := k.Produce(t.Context(), []events.Event{{UserID: "u", ItemID: "i", TS: 1_700_000_000_000, Kind: "purchase"}}); err != nil {
		t.Fatal(err)
	}
	for _, c := range []struct {
		since time.Duration
		lines int
	}{{-time.Minute, 2}, {time.Minute, 1}} { // the first line is the header
		var out strings.Builder
		if err := writePurchases(slog.New(slog.DiscardHandler), strings.Join(cluster.ListenAddrs(), ","), time.Now().Add(c.since).UnixMilli(), &out); err != nil {
			t.Fatal(err)
		}
		if n := strings.Count(out.String(), "\n"); n != c.lines {
			t.Errorf("since %v from now: %d lines, want %d: %q", c.since, n, c.lines, out.String())
		}
	}
}
