package events

import (
	"bytes"
	"cmp"
	"context"
	"errors"
	"fmt"
	"log/slog"
	"slices"
	"strings"
	"sync"
	"testing"
	"time"

	"github.com/twmb/franz-go/pkg/kerr"
	"github.com/twmb/franz-go/pkg/kfake"
	"github.com/twmb/franz-go/pkg/kgo"
	"github.com/twmb/franz-go/pkg/kmsg"

	"github.com/sHyanorn/recserve/internal/infratest"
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
	if lag := tail.Lag(); lag != 10 {
		t.Errorf("Lag() = %d before the first fetch, want the 10 records to catch up", lag)
	}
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

// NewTail returns ErrNoBroker when no broker answers for AnswerLimit, whether
// connections are refused or stay without an answer, and one that begins to
// answer in time is read. An address that cannot be read is no broker that is
// down.
func TestTailWithoutABroker(t *testing.T) {
	defer func(l time.Duration) { AnswerLimit = l }(AnswerLimit)
	AnswerLimit = time.Second
	brokers := fakeCluster(t, "t", 1)
	proxy := infratest.NewProxy(t, brokers[0])
	open := func(addr string) error {
		start := time.Now()
		tail, err := NewTail(context.Background(), []string{addr}, "t", time.Now(), slog.New(slog.DiscardHandler))
		if err == nil {
			tail.Close()
		}
		if took := time.Since(start); took > 4*AnswerLimit {
			t.Errorf("%s: %v after %v, want an answer or an error after about %v", addr, err, took, AnswerLimit)
		}
		return err
	}
	for name, away := range map[string]func(){"refused": proxy.Refuse, "silent": proxy.Blackhole} {
		away()
		if err := open(proxy.Addr()); !errors.Is(err, ErrNoBroker) {
			t.Errorf("%s: %v, want ErrNoBroker", name, err)
		}
	}
	proxy.Refuse()
	time.AfterFunc(AnswerLimit/3, proxy.Pass)
	if err := open(proxy.Addr()); err != nil {
		t.Errorf("a broker back within the wait: %v", err)
	}
	if err := open("localhost:kafka"); err == nil || errors.Is(err, ErrNoBroker) {
		t.Errorf("an address without a port number: %v, want an error of the setting", err)
	}
}

// NewTail waits for a topic that does not exist yet, until its context
// ends. That is a broker's answer, and no broker that is down.
func TestTailWaitsForTheTopic(t *testing.T) {
	cluster, err := kfake.NewCluster(kfake.NumBrokers(1))
	if err != nil {
		t.Fatal(err)
	}
	defer cluster.Close()
	brokers := cluster.ListenAddrs()
	ctx, cancel := context.WithTimeout(context.Background(), 1500*time.Millisecond)
	defer cancel()
	if _, err := NewTail(ctx, brokers, "missing", time.Now(), slog.New(slog.DiscardHandler)); !errors.Is(err, context.DeadlineExceeded) || errors.Is(err, ErrNoBroker) {
		t.Fatalf("NewTail on a missing topic: %v, want the context's end and no ErrNoBroker", err)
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

// Records that a poll returns just as its time runs out are applied, and the
// partition counts as read: the client does not give them again, and without
// them CatchUp would wait for ever and say nothing (D484).
func TestRecordsThatComeAsThePollEnds(t *testing.T) {
	tail := &Tail{topic: "t", log: slog.New(slog.DiscardHandler), behind: map[int32]int64{0: 2}, until: map[int32]int64{0: 2}, next: map[int32]int64{0: 0}}
	ctx, cancel := context.WithCancel(context.Background())
	cancel()
	n, poison := 0, 0
	apply := func(evs []Event, p int) { n, poison = n+len(evs), poison+p }
	if err := tail.take(ctx, kgo.NewErrFetch(ctx.Err()), apply); !errors.Is(err, context.Canceled) || n+poison != 0 || len(tail.until) != 1 {
		t.Fatalf("nothing came: %v after %d events, %d partitions left; want the context's end, 0 and 1", err, n, len(tail.until))
	}
	records := []*kgo.Record{{Offset: 0, Value: []byte(`{"user_id":"u","item_id":"i","ts":1700000000000}`)}, {Offset: 1, Value: []byte("none")}}
	fetches := kgo.Fetches{{Topics: []kgo.FetchTopic{{Topic: "t", Partitions: []kgo.FetchPartition{{Partition: 0, HighWatermark: 2, Records: records}}}}}}
	if err := tail.take(ctx, fetches, apply); err != nil || n != 1 || poison != 1 || len(tail.until) != 0 || tail.Lag() != 0 {
		t.Fatalf("two records: %v after %d events and %d without one, %d partitions left, lag %d; want 1, 1, 0 and 0", err, n, poison, len(tail.until), tail.Lag())
	}
}

// catchUpWithin runs CatchUp on tail for at most limit and returns the
// events and records without one it read, and its error.
func catchUpWithin(tail *Tail, limit time.Duration) (n, poison int, err error) {
	ctx, cancel := context.WithTimeout(context.Background(), limit)
	defer cancel()
	err = tail.CatchUp(ctx, func(evs []Event, p int) { n, poison = n+len(evs), poison+p })
	return n, poison, err
}

// The events of a fetch come in the order of their times, whichever
// partitions hold them, so that the stream state takes most of them at the end
// of its lists: a topic read in partition order took it five times as long
// (D103).
func TestTailGivesAFetchInTimeOrder(t *testing.T) {
	brokers := fakeCluster(t, "t", 3)
	for p := range int32(3) {
		var values []string
		for i := range int64(100) {
			values = append(values, eventValue("u", 1+3*i+int64(p)))
		}
		produceAt(t, brokers, "t", p, time.Now(), values...)
	}
	tail, err := NewTail(context.Background(), brokers, "t", time.Now().Add(-time.Hour), slog.New(slog.DiscardHandler))
	if err != nil {
		t.Fatal(err)
	}
	defer tail.Close()
	ctx, cancel := context.WithTimeout(context.Background(), 10*time.Second)
	defer cancel()
	if err := tail.CatchUp(ctx, func(evs []Event, _ int) {
		if !slices.IsSortedFunc(evs, func(a, b Event) int { return cmp.Compare(a.TS, b.TS) }) {
			t.Errorf("a fetch of %d events is not in the order of their times", len(evs))
		}
	}); err != nil {
		t.Fatal(err)
	}
}

// A partition whose records up to the end NewTail listed are deleted before
// CatchUp reads them, as Kafka's retention deletes them, counts as read:
// CatchUp returns and logs the partition. The cluster holds every fetch
// until the records are deleted.
func TestCatchUpAfterRecordsDeleted(t *testing.T) {
	brokers, release := heldCluster(t, "t")
	produceValues(t, brokers, "t", eventValue("a", 1), eventValue("b", 2), eventValue("c", 3), eventValue("d", 4), eventValue("e", 5))
	var logged syncBuffer
	tail, err := NewTail(context.Background(), brokers, "t", time.Now().Add(-time.Hour), slog.New(slog.NewTextHandler(&logged, nil)))
	if err != nil {
		t.Fatal(err)
	}
	defer tail.Close()
	deleteRecords(t, brokers, "t", 0, 5)
	release()
	n, _, err := catchUpWithin(tail, 10*time.Second)
	if err != nil {
		t.Fatalf("CatchUp after the records were deleted: %v after %d events", err, n)
	}
	if !strings.Contains(logged.String(), "partition=0") {
		t.Errorf("no line names the partition:\n%s", logged.String())
	}
}

// Kafka has deleted every record of the partition, all stamped since the
// tail's time, as its retention deletes an idle partition's last segment:
// a warning names the partition, and Complete is past their stamps.
func TestTailAfterEveryRecordDeleted(t *testing.T) {
	brokers := fakeCluster(t, "t", 1)
	now := time.Now().Truncate(time.Millisecond)
	at := now.Add(-10 * time.Minute)
	produceAt(t, brokers, "t", 0, at, eventValue("a", 1), eventValue("b", 2))
	deleteRecords(t, brokers, "t", 0, 2)
	var logged syncBuffer
	tail, err := NewTail(context.Background(), brokers, "t", now.Add(-2*time.Hour), slog.New(slog.NewTextHandler(&logged, nil)))
	if err != nil {
		t.Fatal(err)
	}
	defer tail.Close()
	if !strings.Contains(logged.String(), "partition=0") || !tail.Complete().After(at) {
		t.Errorf("records stamped %v deleted: Complete() = %v, want a later time and a line naming partition 0; logged:\n%s", at, tail.Complete(), logged.String())
	}
}

// Kafka deletes the first two of four records stamped since the tail's
// time after NewTail listed the offsets and before the catch-up fetches
// them, and the client resumes at the third: a warning names the
// partition, Complete is past the deleted records' stamps, and Whole is
// false, though the Tail started at offset 0.
func TestCatchUpRecordsDeletedAfterTheListing(t *testing.T) {
	brokers, release := heldCluster(t, "t")
	now := time.Now().Truncate(time.Millisecond)
	at := now.Add(-10 * time.Minute)
	produceAt(t, brokers, "t", 0, at, eventValue("a", 1), eventValue("b", 2), eventValue("c", 3), eventValue("d", 4))
	var logged syncBuffer
	tail, err := NewTail(context.Background(), brokers, "t", now.Add(-2*time.Hour), slog.New(slog.NewTextHandler(&logged, nil)))
	if err != nil {
		t.Fatal(err)
	}
	defer tail.Close()
	deleteRecords(t, brokers, "t", 0, 2)
	release()
	n, _, err := catchUpWithin(tail, 10*time.Second)
	if err != nil || n != 2 {
		t.Fatalf("CatchUp: %v after %d events, want the 2 left", err, n)
	}
	if !strings.Contains(logged.String(), "partition=0") || !tail.Complete().After(at) || tail.Whole() {
		t.Errorf("records stamped %v deleted unread: Complete() = %v, Whole() = %v, want a later time, false and a line naming partition 0; logged:\n%s", at, tail.Complete(), tail.Whole(), logged.String())
	}
}

// As above with every record deleted: Complete is past the listing of the
// ends, after the records' stamps.
func TestCatchUpAllRecordsDeletedAfterTheListing(t *testing.T) {
	brokers, release := heldCluster(t, "t")
	now := time.Now().Truncate(time.Millisecond)
	at := now.Add(-10 * time.Minute)
	produceAt(t, brokers, "t", 0, at, eventValue("a", 1), eventValue("b", 2))
	tail, err := NewTail(context.Background(), brokers, "t", now.Add(-2*time.Hour), slog.New(slog.DiscardHandler))
	if err != nil {
		t.Fatal(err)
	}
	defer tail.Close()
	deleteRecords(t, brokers, "t", 0, 2)
	release()
	if n, _, err := catchUpWithin(tail, 10*time.Second); err != nil || n != 0 {
		t.Fatalf("CatchUp: %v after %d events, want none", err, n)
	}
	if lag := tail.Lag(); lag != 0 {
		t.Errorf("Lag() = %d with every record deleted, want 0", lag)
	}
	if !tail.Complete().After(at) {
		t.Errorf("records stamped %v deleted unread: Complete() = %v, want a later time", at, tail.Complete())
	}
}

// The deleted record and the first record left share a millisecond:
// Complete is past it.
func TestTailCompletePastADeletedStamp(t *testing.T) {
	brokers := fakeCluster(t, "t", 1)
	now := time.Now().Truncate(time.Millisecond)
	at := now.Add(-10 * time.Minute)
	produceAt(t, brokers, "t", 0, at, eventValue("a", 1), eventValue("b", 2), eventValue("c", 3))
	deleteRecords(t, brokers, "t", 0, 1)
	tail, err := NewTail(context.Background(), brokers, "t", now.Add(-2*time.Hour), slog.New(slog.DiscardHandler))
	if err != nil {
		t.Fatal(err)
	}
	defer tail.Close()
	// Reading first keeps Close from meeting the first fetch's answer, a
	// race inside the client.
	if n, _, err := catchUpWithin(tail, 10*time.Second); err != nil || n != 2 {
		t.Fatalf("CatchUp: %v after %d events, want the 2 left", err, n)
	}
	if !tail.Complete().After(at) {
		t.Errorf("a record stamped %v deleted: Complete() = %v, want a later time", at, tail.Complete())
	}
}

// heldCluster returns the brokers of a fake cluster with the topic in one
// partition, whose fetches wait until release is called.
func heldCluster(t *testing.T, topic string) (brokers []string, release func()) {
	t.Helper()
	cluster, err := kfake.NewCluster(kfake.NumBrokers(1), kfake.SeedTopics(1, topic))
	if err != nil {
		t.Fatal(err)
	}
	t.Cleanup(cluster.Close)
	held := make(chan struct{})
	release = sync.OnceFunc(func() { close(held) })
	t.Cleanup(release)
	cluster.ControlKey(kmsg.Fetch.Int16(), func(kmsg.Request) (kmsg.Response, error, bool) {
		cluster.KeepControl()
		cluster.SleepControl(func() { <-held })
		return nil, nil, false
	})
	return cluster.ListenAddrs(), release
}

// deleteRecords deletes the records of the topic's partition before
// offset.
func deleteRecords(t *testing.T, brokers []string, topic string, partition int32, offset int64) {
	t.Helper()
	cl, err := kgo.NewClient(kgo.SeedBrokers(brokers...))
	if err != nil {
		t.Fatal(err)
	}
	defer cl.Close()
	req := kmsg.NewPtrDeleteRecordsRequest()
	rt := kmsg.NewDeleteRecordsRequestTopic()
	rt.Topic = topic
	rp := kmsg.NewDeleteRecordsRequestTopicPartition()
	rp.Partition, rp.Offset = partition, offset
	rt.Partitions = append(rt.Partitions, rp)
	req.Topics = append(req.Topics, rt)
	resp, err := req.RequestWith(context.Background(), cl)
	if err != nil {
		t.Fatal(err)
	}
	if err := kerr.ErrorForCode(resp.Topics[0].Partitions[0].ErrorCode); err != nil {
		t.Fatal(err)
	}
}

// A partition whose last offset before the end NewTail listed is a
// transaction's commit marker counts as read once its records are: CatchUp
// returns them, and the marker is no record without an event.
func TestCatchUpPastATransactionMarker(t *testing.T) {
	brokers := fakeCluster(t, "t", 1)
	cl, err := kgo.NewClient(kgo.SeedBrokers(brokers...), kgo.DefaultProduceTopic("t"), kgo.TransactionalID("x"))
	if err != nil {
		t.Fatal(err)
	}
	defer cl.Close()
	if err := cl.BeginTransaction(); err != nil {
		t.Fatal(err)
	}
	for _, v := range []string{eventValue("a", 1), eventValue("b", 2), eventValue("c", 3)} {
		if err := cl.ProduceSync(context.Background(), &kgo.Record{Value: []byte(v)}).FirstErr(); err != nil {
			t.Fatal(err)
		}
	}
	if err := cl.EndTransaction(context.Background(), kgo.TryCommit); err != nil {
		t.Fatal(err)
	}
	tail, err := NewTail(context.Background(), brokers, "t", time.Now().Add(-time.Hour), slog.New(slog.DiscardHandler))
	if err != nil {
		t.Fatal(err)
	}
	defer tail.Close()
	n, poison, err := catchUpWithin(tail, 10*time.Second)
	if err != nil || n != 3 || poison != 0 {
		t.Fatalf("CatchUp past a commit marker: %v after %d events and %d without one, want 3 and 0", err, n, poison)
	}
}

// With the brokers gone during the catch-up, CatchUp returns an error once
// AnswerLimit has passed without an answer. The cluster answers no fetch,
// so the Tail has read no record when the brokers go.
func TestCatchUpWithoutBrokers(t *testing.T) {
	cluster, err := kfake.NewCluster(kfake.NumBrokers(1), kfake.SeedTopics(1, "t"))
	if err != nil {
		t.Fatal(err)
	}
	cluster.ControlKey(kmsg.Fetch.Int16(), func(kmsg.Request) (kmsg.Response, error, bool) {
		cluster.KeepControl()
		return nil, nil, true
	})
	brokers := cluster.ListenAddrs()
	produceValues(t, brokers, "t", eventValue("a", 1))
	tail, err := NewTail(context.Background(), brokers, "t", time.Now().Add(-time.Hour), slog.New(slog.DiscardHandler))
	if err != nil {
		t.Fatal(err)
	}
	defer tail.Close()
	cluster.Close()
	defer func(l time.Duration) { AnswerLimit = l }(AnswerLimit)
	AnswerLimit = 2 * time.Second
	start := time.Now()
	n, _, err := catchUpWithin(tail, 15*time.Second)
	if !errors.Is(err, ErrNoBroker) || time.Since(start) > 10*time.Second {
		t.Fatalf("CatchUp without brokers: %v after %d events and %v, want ErrNoBroker within 10 s", err, n, time.Since(start).Round(time.Second))
	}
	t.Logf("after %v: %v", time.Since(start).Round(100*time.Millisecond), err)
}

// syncBuffer is a bytes.Buffer safe for concurrent use.
type syncBuffer struct {
	mu sync.Mutex
	b  bytes.Buffer
}

func (s *syncBuffer) Write(p []byte) (int, error) {
	s.mu.Lock()
	defer s.mu.Unlock()
	return s.b.Write(p)
}

func (s *syncBuffer) String() string {
	s.mu.Lock()
	defer s.mu.Unlock()
	return s.b.String()
}
