package events

import (
	"context"
	"errors"
	"fmt"
	"log/slog"
	"slices"
	"sync"
	"testing"
	"time"

	"github.com/twmb/franz-go/pkg/kfake"
	"github.com/twmb/franz-go/pkg/kgo"
	"github.com/twmb/franz-go/pkg/kmsg"
)

func fakeCluster(t *testing.T, topic string, partitions int32) []string {
	t.Helper()
	cluster, err := kfake.NewCluster(kfake.NumBrokers(1), kfake.SeedTopics(partitions, topic))
	if err != nil {
		t.Fatal(err)
	}
	t.Cleanup(cluster.Close)
	return cluster.ListenAddrs()
}

func produceValues(t *testing.T, brokers []string, topic string, values ...string) {
	t.Helper()
	cl, err := kgo.NewClient(kgo.SeedBrokers(brokers...), kgo.DefaultProduceTopic(topic))
	if err != nil {
		t.Fatal(err)
	}
	defer cl.Close()
	records := make([]*kgo.Record, len(values))
	for i, v := range values {
		records[i] = &kgo.Record{Key: fmt.Appendf(nil, "u%d", i), Value: []byte(v)}
	}
	if err := cl.ProduceSync(context.Background(), records...).FirstErr(); err != nil {
		t.Fatal(err)
	}
}

func eventValue(user string, ts int64) string {
	return fmt.Sprintf(`{"user_id":%q,"item_id":"i","ts":%d,"kind":"rating"}`, user, ts)
}

// produceAt produces values to a partition of the topic, each record
// stamped at.
func produceAt(t *testing.T, brokers []string, topic string, partition int32, at time.Time, values ...string) {
	t.Helper()
	cl, err := kgo.NewClient(kgo.SeedBrokers(brokers...), kgo.DefaultProduceTopic(topic), kgo.RecordPartitioner(kgo.ManualPartitioner()))
	if err != nil {
		t.Fatal(err)
	}
	defer cl.Close()
	records := make([]*kgo.Record, len(values))
	for i, v := range values {
		records[i] = &kgo.Record{Value: []byte(v), Partition: partition, Timestamp: at}
	}
	if err := cl.ProduceSync(context.Background(), records...).FirstErr(); err != nil {
		t.Fatal(err)
	}
}

// A Tail reads every partition from its first record stamped at or after a
// time. CatchUp returns once it has read the records produced before the
// Tail was made and stamped since then, and no other; it waits for no
// partition that has none. Run then reads every record produced after,
// counts those that hold no valid event apart, and once all are applied no
// record is left behind.
func TestTailReadsFromATime(t *testing.T) {
	const topic = "events"
	brokers := fakeCluster(t, topic, 3)
	now := time.Now()
	var old, recent []string
	for i := range 10 {
		old = append(old, eventValue(fmt.Sprint("old", i), 1))
		recent = append(recent, eventValue(fmt.Sprint("recent", i), 2))
	}
	for p := range int32(3) {
		produceAt(t, brokers, topic, p, now.Add(-time.Hour), old...)
	}
	// Partition 2 holds no record stamped since the Tail's time.
	produceAt(t, brokers, topic, 0, now.Add(-time.Minute), recent[:4]...)
	produceAt(t, brokers, topic, 1, now.Add(-time.Minute), recent[4:]...)
	tail, err := NewTail(context.Background(), brokers, topic, now.Add(-30*time.Minute), slog.New(slog.DiscardHandler))
	if err != nil {
		t.Fatal(err)
	}
	defer tail.Close()
	var mu sync.Mutex
	var got []string
	invalid := 0
	read := func(evs []Event, bad int) {
		mu.Lock()
		defer mu.Unlock()
		for _, e := range evs {
			got = append(got, e.UserID)
		}
		invalid += bad
	}
	ctx, cancel := context.WithTimeout(context.Background(), 10*time.Second)
	defer cancel()
	if err := tail.CatchUp(ctx, read); err != nil {
		t.Fatalf("CatchUp: %v", err)
	}
	var want []string
	for i := range 10 {
		want = append(want, fmt.Sprint("recent", i))
	}
	slices.Sort(got)
	if !slices.Equal(got, want) {
		t.Fatalf("CatchUp read %v, want %v", got, want)
	}

	var after []string
	for i := range 30 {
		u := fmt.Sprint("after", i)
		after, want = append(after, eventValue(u, 3)), append(want, u)
	}
	produceValues(t, brokers, topic, append(after, "not an event", `{"user_id":"x"}`)...)
	ctx, cancel = context.WithCancel(context.Background())
	done := make(chan error, 1)
	go func() { done <- tail.Run(ctx, read) }()
	deadline := time.Now().Add(10 * time.Second)
	for {
		mu.Lock()
		n, bad := len(got), invalid
		mu.Unlock()
		if n+bad == len(want)+2 && tail.Lag() == 0 {
			break
		}
		if time.Now().After(deadline) {
			t.Fatalf("read %d events and %d invalid records, lag %d; want %d, 2 and 0", n, bad, tail.Lag(), len(want))
		}
		time.Sleep(10 * time.Millisecond)
	}
	cancel()
	if err := <-done; !errors.Is(err, context.Canceled) {
		t.Errorf("Run returned %v, want context.Canceled", err)
	}
	slices.Sort(got)
	slices.Sort(want)
	if !slices.Equal(got, want) {
		t.Errorf("read %v, want %v", got, want)
	}
}

// NewTail waits for a topic that does not exist yet, until its context
// ends.
func TestTailWaitsForTheTopic(t *testing.T) {
	cluster, err := kfake.NewCluster(kfake.NumBrokers(1))
	if err != nil {
		t.Fatal(err)
	}
	defer cluster.Close()
	brokers := cluster.ListenAddrs()
	ctx, cancel := context.WithTimeout(context.Background(), 1500*time.Millisecond)
	defer cancel()
	if _, err := NewTail(ctx, brokers, "missing", time.Now(), slog.New(slog.DiscardHandler)); !errors.Is(err, context.DeadlineExceeded) {
		t.Fatalf("NewTail on a missing topic: %v, want the context's end", err)
	}
	created := make(chan error, 1)
	go func() {
		time.Sleep(1500 * time.Millisecond)
		cl, err := kgo.NewClient(kgo.SeedBrokers(brokers...))
		if err != nil {
			created <- err
			return
		}
		defer cl.Close()
		req := kmsg.NewPtrCreateTopicsRequest()
		rt := kmsg.NewCreateTopicsRequestTopic()
		rt.Topic, rt.NumPartitions, rt.ReplicationFactor = "late", 2, 1
		req.Topics = append(req.Topics, rt)
		_, err = req.RequestWith(context.Background(), cl)
		created <- err
	}()
	ctx, cancel = context.WithTimeout(context.Background(), 10*time.Second)
	defer cancel()
	tail, err := NewTail(ctx, brokers, "late", time.Now(), slog.New(slog.DiscardHandler))
	if err != nil {
		t.Fatalf("NewTail on a topic created after it started: %v", err)
	}
	tail.Close()
	if err := <-created; err != nil {
		t.Fatal(err)
	}
}
