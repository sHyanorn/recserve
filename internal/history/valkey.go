package history

import (
	"context"
	"encoding/binary"
	"encoding/hex"
	"errors"
	"fmt"
	"slices"
	"strconv"
	"time"

	"github.com/valkey-io/valkey-go"

	"github.com/sHyanorn/recserve/internal/valkeyclient"
)

// Valkey is a Store on one Valkey server (docs/DECISIONS.md D033). A user's
// history is the sorted set h:<user> with one member per event, the event
// ID as 16 hex digits followed by the raw item ID, scored by the event
// time. The server orders members of equal score as byte strings, which for
// the fixed-width ID is the order by ID, so both stores order events alike.
// With a retention R, each write of a user's events also takes away those
// more than R before the newest of them and sets the key to expire R
// later, and a read at ts takes only events from ts - R.
type Valkey struct {
	c            *valkeyclient.Client
	prefix       string
	retention    int64  // ms; 0 keeps every event
	retentionKey string // where RecordRetention keeps the retention
}

// idLen is the length of the event ID that starts a member.
const idLen = 16

// Limits of one Append: the events in one ZADD and the ZADDs in one pipeline.
const (
	maxMembers  = 1000
	maxPipeline = 100
)

// NewValkey returns the store on the server c is connected to, which keeps
// events for retention, every event if it is 0.
func NewValkey(c *valkeyclient.Client, retention time.Duration) *Valkey {
	return &Valkey{c: c, prefix: "h:", retention: retention.Milliseconds(), retentionKey: "history-retention"}
}

// RecordRetention keeps the store's retention on the server, in
// milliseconds, for CheckRetention. Ingest, which trims the histories,
// records its own at start (D082).
func (v *Valkey) RecordRetention(ctx context.Context) error {
	err := v.c.Do(ctx, func(c valkey.Client) error {
		return c.Do(ctx, c.B().Set().Key(v.retentionKey).Value(strconv.FormatInt(v.retention, 10)).Build()).Error()
	})
	if err != nil {
		return fmt.Errorf("valkey set %s: %w", v.retentionKey, err)
	}
	return nil
}

// ErrOtherRetention is the error of CheckRetention when the server holds
// another retention than the store's.
var ErrOtherRetention = errors.New("-history-retention differs from ingest's")

// CheckRetention returns an error that wraps ErrOtherRetention if the
// retention recorded on the server differs from the store's, since reads
// would then take another span than the writes keep, and nil if none is
// recorded.
func (v *Valkey) CheckRetention(ctx context.Context) error {
	var raw string
	err := v.c.Do(ctx, func(c valkey.Client) (err error) {
		raw, err = c.Do(ctx, c.B().Get().Key(v.retentionKey).Build()).ToString()
		return err
	})
	if valkey.IsValkeyNil(err) {
		return nil
	}
	if err != nil {
		return fmt.Errorf("valkey get %s: %w", v.retentionKey, err)
	}
	ms, err := strconv.ParseInt(raw, 10, 64)
	if err != nil {
		return fmt.Errorf("valkey %s holds %q: %w", v.retentionKey, raw, err)
	}
	if ms != v.retention {
		return fmt.Errorf("%w: %v here, %v recorded by ingest in Valkey under %s; give both one value",
			ErrOtherRetention, time.Duration(v.retention)*time.Millisecond, time.Duration(ms)*time.Millisecond, v.retentionKey)
	}
	return nil
}

// Ping returns an error if the server does not answer.
func (v *Valkey) Ping(ctx context.Context) error {
	return v.c.Do(ctx, func(c valkey.Client) error { return c.Do(ctx, c.B().Ping().Build()).Error() })
}

func member(e Event) string {
	var id [8]byte
	binary.BigEndian.PutUint64(id[:], e.ID)
	return hex.EncodeToString(id[:]) + e.Item
}

// Append implements Store. ZADD NX leaves a stored event as it is. The
// events are sent as several commands, not as a transaction: after an error
// some may be stored, and appending them again is safe. With a retention,
// each ZADD is followed by a ZREMRANGEBYSCORE of the events more than R
// before the newest of the chunk and a PEXPIRE of R, in the same round
// trip.
func (v *Valkey) Append(ctx context.Context, events []Event) error {
	byUser := map[string][]Event{}
	for _, e := range events {
		if e.TS > MaxTS || e.TS < -MaxTS {
			return fmt.Errorf("event time %d is beyond ±2^53 ms", e.TS)
		}
		byUser[e.User] = append(byUser[e.User], e)
	}
	// One ZADD per user and chunk, pipelined; the commands are built for
	// each attempt, since a command is sent once.
	type zadd struct {
		key    string
		events []Event
	}
	var zadds []zadd
	for user, evs := range byUser {
		for chunk := range slices.Chunk(evs, maxMembers) {
			zadds = append(zadds, zadd{v.prefix + user, chunk})
		}
	}
	for batch := range slices.Chunk(zadds, maxPipeline) {
		err := v.c.Do(ctx, func(c valkey.Client) error {
			cmds := make(valkey.Commands, 0, len(batch))
			for _, z := range batch {
				cmd := c.B().Zadd().Key(z.key).Nx().ScoreMember()
				newest := z.events[0].TS
				for _, e := range z.events {
					cmd = cmd.ScoreMember(float64(e.TS), member(e))
					newest = max(newest, e.TS)
				}
				cmds = append(cmds, cmd.Build())
				if v.retention > 0 {
					cmds = append(cmds,
						c.B().Zremrangebyscore().Key(z.key).Min("-inf").Max("("+strconv.FormatInt(newest-v.retention, 10)).Build(),
						c.B().Pexpire().Key(z.key).Milliseconds(v.retention).Build())
				}
			}
			for _, r := range c.DoMulti(ctx, cmds...) {
				if err := r.Error(); err != nil {
					return err
				}
			}
			return nil
		})
		if err != nil {
			return fmt.Errorf("valkey zadd: %w", err)
		}
	}
	return nil
}

// Before implements Store.
func (v *Valkey) Before(ctx context.Context, user string, ts int64, n int) ([]string, error) {
	// Exclusive upper bound. Past MaxTS a float64 no longer tells times
	// apart, and every stored event is earlier.
	below := "(" + strconv.FormatInt(ts, 10)
	if ts > MaxTS {
		below = "+inf"
	}
	from := "-inf"
	if v.retention > 0 {
		from = strconv.FormatInt(ts-v.retention, 10)
	}
	var out []string
	err := v.c.Do(ctx, func(c valkey.Client) (err error) {
		z := c.B().Zrange().Key(v.prefix + user)
		var cmd valkey.Completed
		if n > 0 { // the last n: read downwards, then turn around
			cmd = z.Min(below).Max(from).Byscore().Rev().Limit(0, int64(n)).Build()
		} else {
			cmd = z.Min(from).Max(below).Byscore().Build()
		}
		out, err = c.Do(ctx, cmd).AsStrSlice()
		return err
	})
	if err != nil {
		return nil, fmt.Errorf("valkey zrange: %w", err)
	}
	if n > 0 {
		slices.Reverse(out)
	}
	for i, m := range out {
		if len(m) < idLen {
			return nil, fmt.Errorf("history of %q holds the malformed member %q", user, m)
		}
		out[i] = m[idLen:]
	}
	return out, nil
}
