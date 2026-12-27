package events

import (
	"context"
	"errors"
	"log/slog"
	"regexp"
	"strconv"
	"strings"
	"testing"
	"time"
)

// weekly.sh gets the purchases that gateways took since a time and no other
// kind, each with its own time beside that at which it came, and an ID that
// holds a comma or a quote whole.
func TestWritePurchases(t *testing.T) {
	brokers := fakeCluster(t, "events", 3)
	now := time.Now()
	produceAt(t, brokers, "events", 1, now.Add(-2*time.Hour), `{"user_id":"before","item_id":"i","ts":1700000000000,"kind":"purchase"}`)
	k := newKafka(t, brokers, "events", time.Second)
	if err := k.Produce(t.Context(), []Event{
		{UserID: `a,"b`, ItemID: "i", TS: 1700000000001, Kind: "purchase"},
		{UserID: "u", ItemID: "seen", TS: 1700000000002, Kind: "view"},
		{UserID: "u", ItemID: "no kind", TS: 1700000000003},
	}); err != nil {
		t.Fatal(err)
	}
	var out strings.Builder
	if err := WritePurchases(t.Context(), brokers, "events", now.Add(-time.Hour), &out, slog.New(slog.DiscardHandler)); err != nil {
		t.Fatal(err)
	}
	m := regexp.MustCompile(`^came,user_id,item_id,ts\n(\d+),"a,""b",i,1700000000001\n$`).FindStringSubmatch(out.String())
	if m == nil {
		t.Fatalf("got %q", out.String())
	}
	if came, err := strconv.ParseInt(m[1], 10, 64); err != nil || came < now.UnixMilli() || came > time.Now().UnixMilli() {
		t.Errorf("came at %s, want a time from %d on", m[1], now.UnixMilli())
	}
}

var errFull = errors.New("no space left on device")

type fullDisk struct{}

func (fullDisk) Write([]byte) (int, error) { return 0, errFull }

// A disk that fills while the purchases are written is an error: the file
// would lack the last of them.
func TestWritePurchasesToAFullDisk(t *testing.T) {
	brokers := fakeCluster(t, "events", 1)
	produceValues(t, brokers, "events", `{"user_id":"u","item_id":"i","ts":1700000000000,"kind":"purchase"}`)
	if err := WritePurchases(t.Context(), brokers, "events", time.Now().Add(-time.Hour), fullDisk{}, slog.New(slog.DiscardHandler)); !errors.Is(err, errFull) {
		t.Errorf("got %v, want %v", err, errFull)
	}
}

// Purchases that Kafka may have deleted since the time asked for are an
// error: a round without them would lack orders.
func TestWritePurchasesThatKafkaDeleted(t *testing.T) {
	brokers := fakeCluster(t, "events", 1)
	since := time.Now().Add(-time.Hour)
	const purchase = `{"user_id":"u","item_id":"i","ts":1700000000000,"kind":"purchase"}`
	produceAt(t, brokers, "events", 0, since.Add(-time.Minute), purchase)
	produceAt(t, brokers, "events", 0, since.Add(time.Minute), purchase, purchase)
	write := func(ctx context.Context) error {
		return WritePurchases(ctx, brokers, "events", since, &strings.Builder{}, slog.New(slog.DiscardHandler))
	}
	if err := write(t.Context()); err != nil {
		t.Fatalf("with a record from before: %v", err)
	}
	deleteRecords(t, brokers, "events", 0, 2)
	if err := write(t.Context()); err == nil || !strings.Contains(err.Error(), "may be deleted from Kafka") {
		t.Errorf("got %v, want an error", err)
	}
}
