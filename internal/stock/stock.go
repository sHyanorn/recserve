// Package stock keeps the items a shop cannot sell now, which every answer
// leaves out (docs/DECISIONS.md D112): on the Valkey server, where every
// gateway finds the list, also after a restart, or without one in this
// process.
package stock

import (
	"context"
	"crypto/sha256"
	"encoding/json"
	"errors"
	"fmt"
	"log/slog"
	"maps"
	"slices"
	"strconv"
	"strings"
	"sync"
	"sync/atomic"
	"time"

	"github.com/prometheus/client_golang/prometheus"
	"github.com/valkey-io/valkey-go"

	"github.com/sHyanorn/recserve/internal/valkeyclient"
)

const (
	// Max bounds the items of the list, which each request copies.
	Max = 100_000
	// every is how often Follow reads the list: a change reaches the other
	// gateways within it.
	every = time.Second
	// stale is how long after its last read the list counts as current.
	stale = 5 * every
)

// ErrTooMany is the error of a change after which the list would hold more
// than Max items.
var ErrTooMany = fmt.Errorf("the list can hold %d items", Max)

// List is the list as one change left it. It does not change.
type List struct {
	Items   []string // ascending, each once
	Changed int64    // when, in ms; 0 for a list never set
	Digest  string   // of Items, "" without any
	raw     []byte   // Items in JSON
}

func newList(items []string, changed int64) (*List, error) {
	raw, err := json.Marshal(items)
	if err != nil {
		return nil, err
	}
	l := &List{Items: items, Changed: changed, raw: raw}
	if len(items) > 0 {
		sum := sha256.Sum256(raw)
		l.Digest = fmt.Sprintf("%x", sum[:16])
	}
	return l, nil
}

// rev names the change, "" for a list never set.
func (l *List) rev() string {
	if l.Changed == 0 {
		return ""
	}
	return fmt.Sprintf("%d-%s", l.Changed, l.Digest)
}

// Stock is the list as this gateway knows it. It is safe for concurrent use.
type Stock struct {
	c   *valkeyclient.Client // nil without Valkey
	key string               // a hash of the fields rev and items

	mu   sync.Mutex // held by a read or a change of the server's list
	cur  atomic.Pointer[List]
	read atomic.Pointer[time.Time] // when cur was last the server's; nil before the first read

	noGiveBack bool // test only: the broken variant that takes over an older list
}

// New returns the list on the server c is connected to, which Read and Follow
// read, or an empty one in this process if c is nil.
func New(c *valkeyclient.Client) *Stock {
	s := &Stock{c: c, key: "out-of-stock"}
	s.cur.Store(&List{})
	return s
}

// List returns the list, and false if it may have changed unseen: the server
// has not been read for stale, or not since the start.
func (s *Stock) List() (*List, bool) {
	read := s.read.Load()
	return s.cur.Load(), s.c == nil || read != nil && time.Since(*read) < stale
}

// Local reports whether the list is in this process alone.
func (s *Stock) Local() bool { return s.c == nil }

// Follow reads the server's list again and again until ctx ends.
func (s *Stock) Follow(ctx context.Context, log *slog.Logger) {
	_, current := s.List()
	for s.c != nil {
		select {
		case <-ctx.Done():
			return
		case <-time.After(every):
		}
		err := s.Read(ctx)
		was := current
		if _, current = s.List(); was != current && ctx.Err() == nil {
			if current {
				log.Info("the list of items out of stock is read again", "items", len(s.cur.Load().Items))
			} else {
				log.Warn("the list of items out of stock cannot be read: the answers go on with the last one and report stock_unavailable", "err", err)
			}
		}
	}
}

// Read takes over the server's list.
func (s *Stock) Read(ctx context.Context) error {
	if s.c == nil {
		return nil
	}
	ctx, cancel := context.WithTimeout(ctx, every)
	defer cancel()
	s.mu.Lock()
	defer s.mu.Unlock()
	return s.sync(ctx)
}

// Replace makes items the list and returns the one before and the new one.
func (s *Stock) Replace(ctx context.Context, items []string) (was, is *List, err error) {
	return s.change(ctx, func(set map[string]bool) {
		clear(set)
		for _, i := range items {
			set[i] = true
		}
	})
}

// Update adds items to the list, takes others from it and returns the list
// before and the new one.
func (s *Stock) Update(ctx context.Context, add, remove []string) (was, is *List, err error) {
	return s.change(ctx, func(set map[string]bool) {
		for _, i := range add {
			set[i] = true
		}
		for _, i := range remove {
			delete(set, i)
		}
	})
}

// change applies edit to the list. After an error the server may hold the
// change all the same, and making it again is safe.
func (s *Stock) change(ctx context.Context, edit func(map[string]bool)) (was, is *List, err error) {
	s.mu.Lock()
	defer s.mu.Unlock()
	for {
		if s.c != nil {
			if err := s.sync(ctx); err != nil {
				return nil, nil, err
			}
		}
		was = s.cur.Load()
		set := make(map[string]bool, len(was.Items))
		for _, i := range was.Items {
			set[i] = true
		}
		if edit(set); len(set) > Max {
			return nil, nil, fmt.Errorf("%w, and it would hold %d", ErrTooMany, len(set))
		}
		// Later than the change before, also if another gateway with a clock
		// ahead of this one's made it: the latest change wins (sync).
		if is, err = newList(slices.Sorted(maps.Keys(set)), max(time.Now().UnixMilli(), was.Changed+1)); err != nil {
			return nil, nil, err
		}
		won := true
		if s.c != nil {
			if won, err = s.put(ctx, was.rev(), is); err != nil {
				return nil, nil, err
			}
		}
		if won {
			s.cur.Store(is)
			return was, is, nil
		}
	}
}

// sync makes this gateway's list and the server's the same, the one changed
// last: a server that lost the last change, as after an unclean stop, gets it
// back. The caller holds mu.
func (s *Stock) sync(ctx context.Context) error {
	for {
		at, cur := time.Now(), s.cur.Load()
		var rev string
		var got []valkey.ValkeyMessage
		err := s.c.Do(ctx, func(c valkey.Client) (err error) {
			rev, err = c.Do(ctx, c.B().Hget().Key(s.key).Field("rev").Build()).ToString()
			if valkey.IsValkeyNil(err) {
				err = nil
			}
			if err == nil && rev != cur.rev() {
				got, err = c.Do(ctx, c.B().Hmget().Key(s.key).Field("rev", "items").Build()).ToArray()
			}
			return err
		})
		if err != nil {
			return fmt.Errorf("valkey %s: %w", s.key, err)
		}
		if got != nil {
			l, err := parse(got)
			if err != nil {
				return fmt.Errorf("valkey %s: %w", s.key, err)
			}
			if l.Changed < cur.Changed && !s.noGiveBack {
				if won, err := s.put(ctx, l.rev(), cur); err != nil {
					return err
				} else if !won {
					continue
				}
			} else {
				s.cur.Store(l)
			}
		}
		s.read.Store(&at)
		return nil
	}
}

// parse reads the fields rev and items of the hash, both nil for a list never
// set.
func parse(fields []valkey.ValkeyMessage) (*List, error) {
	if len(fields) != 2 {
		return nil, fmt.Errorf("%d fields", len(fields))
	}
	if fields[0].IsNil() {
		return &List{}, nil
	}
	rev, err := fields[0].ToString()
	if err != nil {
		return nil, err
	}
	var items []string
	if err := fields[1].DecodeJSON(&items); err != nil {
		return nil, err
	}
	ms, _, _ := strings.Cut(rev, "-")
	changed, err := strconv.ParseInt(ms, 10, 64)
	if err != nil {
		return nil, err
	}
	l, err := newList(items, changed)
	if err == nil && l.rev() != rev {
		err = errors.New("the items are not those of rev")
	}
	return l, err
}

// putScript sets the list if the server still holds the one it replaces.
const putScript = `if (redis.call('HGET', KEYS[1], 'rev') or '') ~= ARGV[1] then return 0 end
redis.call('HSET', KEYS[1], 'rev', ARGV[2], 'items', ARGV[3])
return 1`

// put writes l in the place of the list was names, and returns false if the
// server holds another by now.
func (s *Stock) put(ctx context.Context, was string, l *List) (won bool, err error) {
	err = s.c.Do(ctx, func(c valkey.Client) error {
		n, err := c.Do(ctx, c.B().Eval().Script(putScript).Numkeys(1).Key(s.key).Arg(was, l.rev(), string(l.raw)).Build()).AsInt64()
		won = n == 1
		return err
	})
	if err != nil {
		return false, fmt.Errorf("valkey %s: %w", s.key, err)
	}
	return won, nil
}

var (
	itemsDesc = prometheus.NewDesc("recserve_out_of_stock_items",
		"Items of the list of items out of stock, which every answer leaves out, as this gateway knows it (D112).", nil, nil)
	changedDesc = prometheus.NewDesc("recserve_out_of_stock_updated_timestamp_seconds",
		"Unix time of the last change of the list of items out of stock, one that left it as it was included; absent for a list never set (D112).", nil, nil)
)

// Describe implements prometheus.Collector.
func (s *Stock) Describe(ch chan<- *prometheus.Desc) { ch <- itemsDesc; ch <- changedDesc }

// Collect implements prometheus.Collector.
func (s *Stock) Collect(ch chan<- prometheus.Metric) {
	l := s.cur.Load()
	ch <- prometheus.MustNewConstMetric(itemsDesc, prometheus.GaugeValue, float64(len(l.Items)))
	if l.Changed > 0 {
		ch <- prometheus.MustNewConstMetric(changedDesc, prometheus.GaugeValue, float64(l.Changed)/1000)
	}
}
