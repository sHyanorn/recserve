package events

import (
	"context"
	"encoding/json"
	"fmt"
	"slices"
	"strconv"
	"time"

	"github.com/prometheus/client_golang/prometheus"
	"github.com/twmb/franz-go/pkg/kgo"
)

// Topic is the topic the gateway produces to and the ingest consumer reads.
const Topic = "events"

// FetchWait is how long a broker holds a fetch that finds no record. A consumer's first fetch goes out as soon as one partition is ready, and
// the others wait for its answer: with the client's default of 5 seconds a purchase right after a restart was that late (D317).
const FetchWait = 500 * time.Millisecond

// AcceptedHeader is the header in which a record gives the time the
// gateway handed its event to the producer, in nanoseconds since the Unix
// epoch, in decimal: where the event's freshness starts (D075).
const AcceptedHeader = "accepted_ns"

// FreshnessBuckets are the buckets of the freshness histograms, the
// gateway's stream state's and ingest's, in seconds: from 0.5 ms, each 1.25
// times the one before, to about 55 s, and among them R3's predicted bounds
// and pass bound, 5, 10, 25 and 50 ms and 1 s, so that a quantile read as
// its bucket's upper bound is held against them exactly.
var FreshnessBuckets = func() []float64 {
	b := append(prometheus.ExponentialBuckets(0.0005, 1.25, 53), 0.005, 0.010, 0.025, 0.050, 1)
	slices.Sort(b)
	return b
}()

// Accepted returns the time r's AcceptedHeader gives, if it gives one.
func Accepted(r *kgo.Record) (time.Time, bool) {
	for _, h := range r.Headers {
		if h.Key == AcceptedHeader {
			ns, err := strconv.ParseInt(string(h.Value), 10, 64)
			if err != nil {
				return time.Time{}, false
			}
			return time.Unix(0, ns), true
		}
	}
	return time.Time{}, false
}

// Kafka produces each event as one record keyed by its user, so a user's
// events stay in one partition in the order they were produced. The
// producer is idempotent and waits for the acknowledgment of every in-sync
// replica, the client's defaults.
type Kafka struct{ c *kgo.Client }

// NewKafka returns a producer to the topic. It does not connect: brokers
// that are down fail a Produce, not the start. Until the topic's metadata
// is loaded, a record fails once it has waited for the timeout; after that,
// a record waiting through a broker outage stays buffered and is produced
// when the broker is back (D034, point 4).
func NewKafka(brokers []string, topic string, timeout time.Duration) (*Kafka, error) {
	if timeout < time.Second {
		return nil, fmt.Errorf("events timeout %v: the Kafka client takes no record timeout below 1s", timeout)
	}
	c, err := kgo.NewClient(
		kgo.SeedBrokers(brokers...),
		kgo.DefaultProduceTopic(topic),
		kgo.ProducerLinger(0), // a request waits for its records; batches still form while a produce request is in flight
		kgo.RecordDeliveryTimeout(timeout),
	)
	if err != nil {
		return nil, err
	}
	return &Kafka{c: c}, nil
}

// Close fails the records still buffered and closes the connections.
func (k *Kafka) Close() { k.c.Close() }

// Produce implements Producer: nil means the brokers acknowledged every
// record, each of which gives in AcceptedHeader the time Produce began. It
// returns when ctx ends even if the client cannot give up a record yet:
// one already sent stays with an idempotent producer until its outcome is
// known, and may still be written.
func (k *Kafka) Produce(ctx context.Context, events []Event) error {
	records := make([]*kgo.Record, len(events))
	accepted := []kgo.RecordHeader{{Key: AcceptedHeader, Value: strconv.AppendInt(nil, time.Now().UnixNano(), 10)}}
	for i, e := range events {
		v, err := json.Marshal(e)
		if err != nil {
			return err
		}
		records[i] = &kgo.Record{Key: []byte(e.UserID), Value: v, Headers: accepted}
	}
	results := make(chan error, len(records))
	for _, r := range records {
		// Not ctx: when the context of a batch's first record ends, the
		// client fails every record buffered for that partition, other
		// requests' too. A full buffer fails the record at once.
		k.c.TryProduce(context.Background(), r, func(_ *kgo.Record, err error) { results <- err })
	}
	var first error
	for range records {
		select {
		case err := <-results:
			if first == nil {
				first = err
			}
		case <-ctx.Done():
			return ctx.Err()
		}
	}
	return first
}
