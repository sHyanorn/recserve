package events

import (
	"cmp"
	"context"
	"errors"
	"fmt"
	"log/slog"
	"slices"
	"sync/atomic"
	"time"

	"github.com/twmb/franz-go/pkg/kerr"
	"github.com/twmb/franz-go/pkg/kgo"
	"github.com/twmb/franz-go/pkg/kmsg"
)

// tailErrorWait is the wait before the next poll after a fetch error. The
// client hands back an error it does not retry on every poll.
const tailErrorWait = time.Second

// topicWait is the wait before NewTail asks again for a topic that does not
// exist yet, and brokerWait the one before it asks brokers that did not
// answer.
const (
	topicWait  = time.Second
	brokerWait = 200 * time.Millisecond
)

// catchUpCheck is how often CatchUp lists the first offsets of the
// partitions it waits for, which also tells whether the brokers answer.
const catchUpCheck = time.Second

// ErrNoBroker is the error of NewTail and CatchUp when no broker answered,
// or one answered that it cannot serve yet, as while it starts. A wrong
// address looks the same (D103).
var ErrNoBroker = errors.New("no answer from the brokers")

// AnswerLimit is how long NewTail and CatchUp wait for an answer of the
// brokers before they return ErrNoBroker; tests shorten it.
var AnswerLimit = 10 * time.Second

// Tail reads every partition of a topic from its first record stamped at
// or after a time, outside any consumer group and committing nothing, so
// each reader gets every event produced since then (D062).
type Tail struct {
	cl       *kgo.Client
	topic    string
	log      *slog.Logger
	lag      atomic.Int64
	behind   map[int32]int64 // each partition's records not yet read, as of NewTail's listing or its last fetch that returned records
	until    map[int32]int64 // the end offsets NewTail listed of the partitions not yet read up to them
	next     map[int32]int64 // the offset of each partition's next record, which a fetch that starts later skipped
	listed   int64           // a millisecond after NewTail listed the end offsets, past the stamps of the records before them
	complete atomic.Int64    // the time, in milliseconds, from which on the Tail reads every record the topic was given
	whole    atomic.Bool     // the Tail reads every record the topic was given: it started at each partition's offset 0 and skipped none since
}

// NewTail lists the end offsets of the topic's partitions and the offset
// of each one's first record stamped at or after since, and returns a Tail
// that reads from the latter. Kafka may have deleted records stamped since
// then from a partition whose first record stamped since then is its first
// record left, at an offset above 0, or that has no record left before its
// end at an offset above 0: a warning names the partition and the time from
// which on the Tail reads every record, which Complete gives. It waits for
// the topic to exist until ctx ends, and AnswerLimit for a broker to answer.
func NewTail(ctx context.Context, brokers []string, topic string, since time.Time, log *slog.Logger) (*Tail, error) {
	if err := reach(ctx, brokers); err != nil {
		return nil, err
	}
	// The ends first: a record produced after this listing is at or past
	// its partition's end, so it is read whatever the next one gives.
	ends, err := EndOffsets(ctx, brokers, topic)
	if err != nil {
		return nil, noBroker(err)
	}
	listed := time.Now().UnixMilli() + 1
	starts, stamps, err := listOffsets(ctx, brokers, topic, since.UnixMilli())
	if err != nil {
		return nil, noBroker(err)
	}
	firsts, _, err := listOffsets(ctx, brokers, topic, -2)
	if err != nil {
		return nil, noBroker(err)
	}
	t := &Tail{topic: topic, log: log, behind: map[int32]int64{}, until: map[int32]int64{}, next: map[int32]int64{}, listed: listed}
	t.complete.Store(since.UnixMilli())
	t.whole.Store(true)
	offsets := make(map[int32]kgo.Offset, len(ends))
	for p, end := range ends {
		start := starts[p]
		switch {
		case start < 0 && firsts[p] > 0 && firsts[p] >= end: // no record left before the end
			start = end
			t.lost(p, listed, "records stamped since the start may be deleted", "start", since)
		case start < 0: // no record stamped since then
			start = end
		case start == firsts[p] && start > 0:
			// The records before it may be stamped at its time. A start
			// below the first offset, after a deletion between the two
			// listings, is found at the first fetch, which gives the first
			// record's time.
			t.lost(p, stamps[p]+1, "records stamped since the start may be deleted", "start", since)
		}
		offsets[p], t.next[p] = kgo.NewOffset().At(start), start
		if start > 0 {
			t.whole.Store(false)
		}
		if start < end {
			t.until[p], t.behind[p] = end, end-start
			t.lag.Add(end - start)
		}
	}
	// The control records too, so that a transaction's marker before an
	// end counts as read.
	cl, err := kgo.NewClient(kgo.SeedBrokers(brokers...), kgo.ConsumePartitions(map[string]map[int32]kgo.Offset{topic: offsets}), kgo.KeepControlRecords(), kgo.FetchMaxWait(FetchWait))
	if err != nil {
		return nil, err
	}
	t.cl = cl
	return t, nil
}

// reach returns once a broker answers, or ErrNoBroker after AnswerLimit.
func reach(ctx context.Context, brokers []string) error {
	cl, err := kgo.NewClient(kgo.SeedBrokers(brokers...))
	if err != nil {
		return err // an address that cannot be read
	}
	defer cl.Close()
	ctx, cancel := context.WithTimeout(ctx, AnswerLimit)
	defer cancel()
	for {
		err := cl.Ping(ctx)
		if err == nil {
			return nil
		}
		select {
		case <-ctx.Done():
			return fmt.Errorf("%w: %w", ErrNoBroker, err)
		case <-time.After(brokerWait):
		}
	}
}

// noBroker returns err, of a request to the brokers, as an ErrNoBroker
// unless it is a broker's answer that no waiting mends: that the topic does
// not exist, once NewTail has waited for it, or that it is refused.
func noBroker(err error) error {
	var answer *kerr.Error
	if errors.As(err, &answer) && (!answer.Retriable || answer == kerr.UnknownTopicOrPartition) {
		return err
	}
	return fmt.Errorf("%w: %w", ErrNoBroker, err)
}

// EndOffsets returns the offset after the last record of each of the
// topic's partitions. It waits for the topic to exist until ctx ends, and
// the client asks a partition's leader again while it does not answer for
// the partition, as a new topic's leaders do not for a while after its
// creation is acknowledged.
func EndOffsets(ctx context.Context, brokers []string, topic string) (map[int32]int64, error) {
	ends, _, err := listOffsets(ctx, brokers, topic, -1)
	return ends, err
}

// listOffsets returns an offset of each of the topic's partitions, waiting
// as EndOffsets does: with ts -1 the offset after its last record, with -2
// that of its first record, otherwise the offset of its first record
// stamped at or after ts, in milliseconds since the Unix epoch, or -1 if
// it has none, and that record's time.
func listOffsets(ctx context.Context, brokers []string, topic string, ts int64) (map[int32]int64, map[int32]int64, error) {
	cl, err := kgo.NewClient(kgo.SeedBrokers(brokers...))
	if err != nil {
		return nil, nil, err
	}
	defer cl.Close()
	return offsets(ctx, cl, topic, ts)
}

// offsets is listOffsets on the client cl.
func offsets(ctx context.Context, cl *kgo.Client, topic string, ts int64) (map[int32]int64, map[int32]int64, error) {
	var mresp *kmsg.MetadataResponse
	var err error
	for {
		meta := kmsg.NewPtrMetadataRequest()
		mt := kmsg.NewMetadataRequestTopic()
		mt.Topic = kmsg.StringPtr(topic)
		meta.Topics = append(meta.Topics, mt)
		if mresp, err = meta.RequestWith(ctx, cl); err != nil {
			return nil, nil, fmt.Errorf("topic %s: %w", topic, err)
		}
		if len(mresp.Topics) != 1 {
			return nil, nil, fmt.Errorf("topic %s: metadata names %d topics", topic, len(mresp.Topics))
		}
		err := kerr.ErrorForCode(mresp.Topics[0].ErrorCode)
		if err == nil {
			break
		}
		if !errors.Is(err, kerr.UnknownTopicOrPartition) {
			return nil, nil, fmt.Errorf("topic %s: %w", topic, err)
		}
		select {
		case <-ctx.Done():
			return nil, nil, fmt.Errorf("topic %s: %w", topic, errors.Join(err, ctx.Err()))
		case <-time.After(topicWait):
		}
	}
	list := kmsg.NewPtrListOffsetsRequest()
	list.ReplicaID = -1
	lt := kmsg.NewListOffsetsRequestTopic()
	lt.Topic = topic
	for _, p := range mresp.Topics[0].Partitions {
		lp := kmsg.NewListOffsetsRequestTopicPartition()
		lp.Partition, lp.Timestamp = p.Partition, ts
		lt.Partitions = append(lt.Partitions, lp)
	}
	list.Topics = append(list.Topics, lt)
	lresp, err := list.RequestWith(ctx, cl)
	if err != nil {
		return nil, nil, fmt.Errorf("topic %s: %w", topic, err)
	}
	offsets, stamps := map[int32]int64{}, map[int32]int64{}
	for _, t := range lresp.Topics {
		for _, p := range t.Partitions {
			if err := kerr.ErrorForCode(p.ErrorCode); err != nil {
				return nil, nil, fmt.Errorf("topic %s, partition %d: %w", topic, p.Partition, err)
			}
			offsets[p.Partition], stamps[p.Partition] = p.Offset, p.Timestamp
		}
	}
	if len(offsets) != len(mresp.Topics[0].Partitions) {
		return nil, nil, fmt.Errorf("topic %s: offsets of %d of its %d partitions", topic, len(offsets), len(mresp.Topics[0].Partitions))
	}
	return offsets, stamps, nil
}

// Run reads until ctx ends and returns its error. It gives apply the
// valid events of each fetch, in the order of their times, each with the
// time its record was accepted if the record gives it, and the number of
// records that held none, which it leaves out. A fetch that starts past a
// partition's next record, as the client resumes at the first record left
// once Kafka has deleted those before it, is warned of, and Complete moves
// past that record's time.
func (t *Tail) Run(ctx context.Context, apply func(events []Event, poison int)) error {
	for {
		if err := t.poll(ctx, apply); err != nil {
			return err
		}
	}
}

// CatchUp reads as Run does until every partition has given its records
// before the end offsets NewTail listed, and returns ctx's error if it
// ends first. A partition whose first record is at or past its end, as
// once the records before it are deleted, counts as read, with a line
// naming it, and Complete moves past the listing of the ends. CatchUp returns
// ErrNoBroker once the brokers have not answered for AnswerLimit; called
// again, it goes on from there.
func (t *Tail) CatchUp(ctx context.Context, apply func(events []Event, poison int)) error {
	answered := time.Now()
	var checked time.Time
	for len(t.until) > 0 {
		pctx, cancel := context.WithTimeout(ctx, catchUpCheck)
		err := t.poll(pctx, apply)
		cancel()
		if err != nil && ctx.Err() != nil {
			return ctx.Err()
		}
		if time.Since(checked) < catchUpCheck {
			continue
		}
		checked = time.Now()
		lctx, cancel := context.WithTimeout(ctx, catchUpCheck)
		firsts, _, err := offsets(lctx, t.cl, t.topic, -2)
		cancel()
		if err != nil {
			if time.Since(answered) >= AnswerLimit {
				return fmt.Errorf("%w: %w", ErrNoBroker, err)
			}
			continue
		}
		answered = checked
		for p, end := range t.until {
			if firsts[p] >= end {
				t.lost(p, t.listed, "records deleted before they were read", "first", firsts[p], "end", end)
				t.next[p] = firsts[p]
				t.lag.Add(-t.behind[p])
				delete(t.behind, p)
				delete(t.until, p)
			}
		}
	}
	return nil
}

// poll reads one fetch and takes it.
func (t *Tail) poll(ctx context.Context, apply func(events []Event, poison int)) error {
	return t.take(ctx, t.cl.PollFetches(ctx), apply)
}

// take gives apply what Run says of fetches, and returns ctx's error if it
// has ended. Records that came just as it ended are taken all the same: the
// client has moved past them and gives them no second time.
func (t *Tail) take(ctx context.Context, fetches kgo.Fetches, apply func(events []Event, poison int)) error {
	if err := ctx.Err(); err != nil && fetches.NumRecords() == 0 {
		return err
	}
	failed := false
	fetches.EachError(func(topic string, partition int32, err error) {
		failed = true
		t.log.Warn("fetch failed", "topic", topic, "partition", partition, "err", err)
	})
	var evs []Event
	invalid := 0
	fetches.EachPartition(func(p kgo.FetchTopicPartition) {
		if len(p.Records) > 0 && p.Records[0].Offset > t.next[p.Partition] {
			r := p.Records[0]
			t.lost(p.Partition, r.Timestamp.UnixMilli()+1, "records deleted before they were read", "next", t.next[p.Partition], "read_from", r.Offset)
		}
		for _, r := range p.Records {
			if r.Attrs.IsControl() {
				continue
			}
			e, err := Decode(r.Value)
			if err != nil {
				invalid++
				continue
			}
			e.Accepted, _ = Accepted(r)
			evs = append(evs, e)
		}
		if n := len(p.Records); n > 0 {
			next := p.Records[n-1].Offset + 1
			t.next[p.Partition] = next
			t.behind[p.Partition] = p.HighWatermark - next
			if next >= t.until[p.Partition] {
				delete(t.until, p.Partition)
			}
		}
	})
	// The partitions come in turns, each over the same time. In time order most
	// events go to the end of the stream state's lists (D103).
	slices.SortStableFunc(evs, func(a, b Event) int { return cmp.Compare(a.TS, b.TS) })
	if len(evs) > 0 || invalid > 0 {
		apply(evs, invalid)
	}
	var lag int64
	for _, n := range t.behind {
		lag += n
	}
	t.lag.Store(lag)
	if failed {
		select {
		case <-ctx.Done():
			return ctx.Err()
		case <-time.After(tailErrorWait):
		}
	}
	return nil
}

// Complete returns the time from which on the Tail reads every record of
// the topic, as far as the offsets show: the time given to NewTail, or a
// later one past the records a warning named as deleted. Each record is
// stamped by its producer's clock, so the bound holds for the clock of the
// record it was taken from.
func (t *Tail) Complete() time.Time { return time.UnixMilli(t.complete.Load()) }

// Whole reports whether the Tail reads every record the topic was given:
// it started at each partition's first offset, 0, so no record was stamped
// before the time given to NewTail or deleted, and no fetch has skipped a
// record since.
func (t *Tail) Whole() bool { return t.whole.Load() }

// lost logs msg with args, naming partition p and the time from, in
// milliseconds, from which on the Tail reads every record, and moves
// Complete there if that is later. Only NewTail and the goroutine that
// reads call it, so one writer at a time.
func (t *Tail) lost(p int32, from int64, msg string, args ...any) {
	t.whole.Store(false)
	args = append([]any{"topic", t.topic, "partition", p}, args...)
	t.log.Warn(msg+": the stream state holds every event from complete_from on", append(args, "complete_from", time.UnixMilli(from))...)
	if from > t.complete.Load() {
		t.complete.Store(from)
	}
}

// Lag returns the records produced but not yet read and applied, summed
// over the partitions, as of NewTail's listing or each partition's last fetch
// that returned records.
func (t *Tail) Lag() int64 { return t.lag.Load() }

// Close closes the connections.
func (t *Tail) Close() { t.cl.Close() }
