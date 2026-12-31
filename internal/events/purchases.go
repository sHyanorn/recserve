package events

import (
	"context"
	"encoding/csv"
	"fmt"
	"io"
	"log/slog"
	"strconv"
	"time"
)

// WritePurchases writes the events of the kind purchase that gateways took at
// or after since to w as CSV, up to the topic's end: when a gateway took it,
// its user, its item and its time, both times in milliseconds since the Unix
// epoch. It fails if Kafka may have deleted some of them (D321).
func WritePurchases(ctx context.Context, brokers []string, topic string, since time.Time, w io.Writer, log *slog.Logger) error {
	t, err := NewTail(ctx, brokers, topic, since, log)
	if err != nil {
		return err
	}
	defer t.Close()
	out := csv.NewWriter(w)
	n, others := 0, 0
	write := func(record ...string) { _ = out.Write(record) } //nolint:errcheck // out.Error gives the first error
	write("came", "user_id", "item_id", "ts")
	err = t.CatchUp(ctx, func(evs []Event, poison int) {
		others += poison
		for _, e := range evs {
			if e.Kind != "purchase" {
				others++
				continue
			}
			n++
			write(strconv.FormatInt(e.Accepted.UnixMilli(), 10), e.UserID, e.ItemID, strconv.FormatInt(e.TS, 10))
		}
	})
	if err != nil {
		return err
	}
	if t.Complete().After(since) {
		return fmt.Errorf("events that came since %s may be deleted from Kafka", since.UTC().Format(time.DateTime))
	}
	log.Info("purchases read", "since", since.UTC(), "purchases", n, "events of other kinds, left out", others)
	out.Flush()
	return out.Error()
}
