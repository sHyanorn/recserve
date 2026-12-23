// Package dataset reads the Amazon Reviews 2023 split files written by
// scripts/data.sh (user_id,parent_asin,rating,timestamp, gzip-compressed).
package dataset

import (
	"compress/gzip"
	"encoding/csv"
	"errors"
	"fmt"
	"io"
	"os"
	"slices"
	"strconv"
	"time"
)

// Row is one interaction.
type Row struct {
	User string
	Item string
	TS   int64 // milliseconds since the Unix epoch
}

// MinTS is the earliest time Read takes, 1e11 ms, in 1973. A time in
// seconds, 1.7e9 in 2023, is below it, and read as milliseconds it would
// make a 14-day window span 14,000 days.
const MinTS = 100_000_000_000

// MaxLead bounds how far after this host's clock an event's time may be, for
// Read and for /v1/events. With a retention, one event years ahead would make
// every other too old to keep (D078, D099).
const MaxLead = 24 * time.Hour

// Read reads a .csv.gz split file. It refuses a row without a user or an
// item, a time before MinTS and one more than MaxLead ahead, as the bundle's
// build does (D085, D088, D099).
func Read(path string) (_ []Row, err error) {
	f, err := os.Open(path)
	if err != nil {
		return nil, err
	}
	defer func() { err = errors.Join(err, f.Close()) }()
	z, err := gzip.NewReader(f)
	if err != nil {
		return nil, fmt.Errorf("%s: %w", path, err)
	}
	r := csv.NewReader(z)
	r.ReuseRecord = true
	head, err := r.Read()
	if err != nil {
		return nil, fmt.Errorf("%s: %w", path, err)
	}
	if !slices.Equal(head, []string{"user_id", "parent_asin", "rating", "timestamp"}) {
		return nil, fmt.Errorf("%s: header %v, want user_id,parent_asin,rating,timestamp", path, head)
	}
	var rows []Row
	last := time.Now().Add(MaxLead).UnixMilli()
	for {
		rec, err := r.Read()
		if errors.Is(err, io.EOF) {
			return rows, nil
		}
		if err != nil {
			return nil, fmt.Errorf("%s: %w", path, err)
		}
		line, _ := r.FieldPos(0)
		if rec[0] == "" {
			return nil, fmt.Errorf("%s line %d: user_id is empty; want the user of the event, so leave out the rows of anonymous users", path, line)
		}
		if rec[1] == "" {
			return nil, fmt.Errorf("%s line %d: parent_asin is empty; want the item of the event", path, line)
		}
		ts, err := strconv.ParseInt(rec[3], 10, 64)
		if err != nil {
			return nil, fmt.Errorf("%s line %d: timestamp %q: %w", path, line, rec[3], err)
		}
		if ts < MinTS {
			return nil, fmt.Errorf("%s line %d: timestamp %d is before 1e11 ms, in 1973, so it looks like seconds; timestamp counts milliseconds since the Unix epoch", path, line, ts)
		}
		if ts > last {
			return nil, fmt.Errorf("%s line %d: timestamp %d, %s, is more than a day after this host's clock", path, line, ts, time.UnixMilli(ts).UTC().Format(time.RFC3339))
		}
		rows = append(rows, Row{User: rec[0], Item: rec[1], TS: ts})
	}
}

// FirstTS returns the earliest timestamp, or 0 for no rows.
func FirstTS(rows []Row) int64 {
	if len(rows) == 0 {
		return 0
	}
	first := rows[0].TS
	for _, r := range rows[1:] {
		first = min(first, r.TS)
	}
	return first
}
