// Package history stores each user's recent events and answers
// point-in-time queries: the items a user interacted with strictly before a
// given time (docs/SPEC.md §7, property 1).
package history

import (
	"cmp"
	"context"
	"crypto/sha256"
	"encoding/binary"
	"hash/maphash"
	"math"
	"slices"
	"strconv"
	"sync"
	"time"
)

// Event is one user event. ID identifies the event: storing the same ID
// twice stores it once. Item is the raw item ID, so a stored history does
// not depend on any bundle's internal IDs.
type Event struct {
	ID   uint64
	User string
	Item string
	TS   int64 // milliseconds since the Unix epoch
}

// MaxTS is the largest event time the Valkey store and the readers of the
// events topic take, 2^53 ms: a Valkey sorted set scores an event by its
// time as a float64, which is exact up to there.
const MaxTS = 1 << 53

// EventID derives an event's ID from its user, item and time, so an event is
// one event however often it comes, from a client or a split file, and
// whatever kind it is given (D094). The word "rating" is hashed as the kind
// of every event: it was the kind of the split files' rows when the ID held
// one, and stored IDs must not change.
func EventID(user, item string, ts int64) uint64 {
	h := sha256.New()
	var n [4]byte
	for _, s := range []string{user, item, strconv.FormatInt(ts, 10), "rating"} {
		binary.LittleEndian.PutUint32(n[:], uint32(len(s)))
		h.Write(n[:])
		h.Write([]byte(s))
	}
	return binary.LittleEndian.Uint64(h.Sum(nil))
}

// Open turns ts into the time of a read that has no end: Before then returns
// the events at and after ts too, and a retention still counts from ts.
func Open(ts int64) int64 { return ts + openEnd }

const openEnd = 2 * MaxTS

// oldest returns the time of the oldest event that a read at ts takes with
// the retention.
func oldest(ts, retention int64) int64 {
	if ts > openEnd {
		ts -= openEnd
	}
	return ts - retention
}

// Store keeps user histories.
type Store interface {
	// Append stores events; events already stored are ignored.
	Append(ctx context.Context, events []Event) error
	// Before returns the raw item IDs and the times of the user's last n
	// stored events with TS < ts, oldest first; all of them if n <= 0. A
	// store with a retention R returns only events with TS >= ts - R.
	Before(ctx context.Context, user string, ts int64, n int) (items []string, times []int64, err error)
}

// order sorts events by time, then by ID.
func order(a, b Event) int {
	if c := cmp.Compare(a.TS, b.TS); c != 0 {
		return c
	}
	return cmp.Compare(a.ID, b.ID)
}

const shards = 64

// Memory is an in-process Store. With a retention R it drops the events
// more than R before the newest event it holds, checking each time that
// time has moved on by R/8.
type Memory struct {
	seed   maphash.Seed
	shards [shards]struct {
		sync.RWMutex
		users map[string][]Event // sorted by order
	}
	retention int64 // ms; 0 keeps every event

	mu            sync.Mutex
	newest, swept int64 // the newest event time taken, and that of the last drop
}

// NewMemory returns an empty in-process store that keeps events for
// retention, every event if it is 0.
func NewMemory(retention time.Duration) *Memory {
	m := &Memory{seed: maphash.MakeSeed(), retention: retention.Milliseconds()}
	for i := range m.shards {
		m.shards[i].users = map[string][]Event{}
	}
	return m
}

func (m *Memory) shard(user string) int { return int(maphash.String(m.seed, user) % shards) }

// Append implements Store.
func (m *Memory) Append(_ context.Context, events []Event) error {
	newest := int64(math.MinInt64)
	for _, e := range events {
		s := &m.shards[m.shard(e.User)]
		s.Lock()
		evs := s.users[e.User]
		i, found := slices.BinarySearchFunc(evs, e, order)
		if !found && !slices.ContainsFunc(evs, func(x Event) bool { return x.ID == e.ID }) {
			s.users[e.User] = slices.Insert(evs, i, e)
		}
		s.Unlock()
		newest = max(newest, e.TS)
	}
	if m.retention > 0 && len(events) > 0 {
		m.drop(newest)
	}
	return nil
}

// Between returns the number of events held with from < TS <= to.
func (m *Memory) Between(from, to int64) int {
	n := 0
	for i := range m.shards {
		s := &m.shards[i]
		s.RLock()
		for _, evs := range s.users {
			n += since(evs, to+1) - since(evs, from+1)
		}
		s.RUnlock()
	}
	return n
}

// drop takes away the events more than the retention before the newest
// event, and the users left with none, once the newest event is R/8 after
// the last time it did.
func (m *Memory) drop(newest int64) {
	m.mu.Lock()
	defer m.mu.Unlock()
	if m.newest = max(m.newest, newest); m.newest-m.swept < max(m.retention/8, 1) {
		return
	}
	m.swept = m.newest
	oldest := m.newest - m.retention
	for i := range m.shards {
		s := &m.shards[i]
		s.Lock()
		for user, evs := range s.users {
			if k := since(evs, oldest); k == len(evs) {
				delete(s.users, user)
			} else if k > 0 {
				s.users[user] = slices.Clone(evs[k:])
			}
		}
		s.Unlock()
	}
}

// since returns the index of the first event of evs, sorted by order, with
// TS >= ts.
func since(evs []Event, ts int64) int {
	i, _ := slices.BinarySearchFunc(evs, ts, func(e Event, t int64) int {
		if e.TS < t {
			return -1
		}
		return 1
	})
	return i
}

// Before implements Store.
func (m *Memory) Before(_ context.Context, user string, ts int64, n int) ([]string, []int64, error) {
	s := &m.shards[m.shard(user)]
	s.RLock()
	defer s.RUnlock()
	evs := s.users[user]
	end, start := since(evs, ts), 0
	if m.retention > 0 {
		start = since(evs, oldest(ts, m.retention))
	}
	if n > 0 {
		start = max(start, end-n)
	}
	items, times := make([]string, 0, end-start), make([]int64, 0, end-start)
	for _, e := range evs[start:end] {
		items, times = append(items, e.Item), append(times, e.TS)
	}
	return items, times, nil
}
