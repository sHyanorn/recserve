package dataset

import (
	"compress/gzip"
	"errors"
	"fmt"
	"os"
	"path/filepath"
	"strconv"
	"strings"
	"testing"
	"time"
)

func writeSplit(t *testing.T, body string) string {
	t.Helper()
	path := filepath.Join(t.TempDir(), "x.csv.gz")
	f, err := os.Create(path)
	if err != nil {
		t.Fatal(err)
	}
	z := gzip.NewWriter(f)
	if _, err := z.Write([]byte(body)); err != nil {
		t.Fatal(err)
	}
	if err := errors.Join(z.Close(), f.Close()); err != nil {
		t.Fatal(err)
	}
	return path
}

func TestRead(t *testing.T) {
	rows, err := Read(writeSplit(t, "user_id,parent_asin,rating,timestamp\nu1,i1,5.0,1700000000000\nu2,i2,3.0,1600000000000\n"))
	if err != nil || len(rows) != 2 || rows[1] != (Row{"u2", "i2", 1600000000000}) {
		t.Fatalf("got %v, %v", rows, err)
	}
	if got := FirstTS(rows); got != 1600000000000 {
		t.Errorf("FirstTS = %d", got)
	}
}

func TestReadSaysWhatItExpectedAndFound(t *testing.T) {
	_, err := Read(writeSplit(t, "user,item,rating,ts\n"))
	if err == nil || !strings.Contains(err.Error(), "[user item rating ts]") || !strings.Contains(err.Error(), "user_id,parent_asin,rating,timestamp") {
		t.Errorf("wrong header: got %v, want the header found and the one expected", err)
	}
	_, err = Read(writeSplit(t, "user_id,parent_asin,rating,timestamp\nu1,i1,5.0,soon\n"))
	if !errors.Is(err, strconv.ErrSyntax) || !strings.Contains(err.Error(), "line 2") {
		t.Errorf("bad timestamp: got %v, want line 2 and the parse error", err)
	}
}

// A file with its times in seconds, as many datasets keep them, would pass
// as events of 1970 and stretch a 14-day window to 14,000 days: a time
// before 1e11 ms, in 1973, is refused and named as seconds.
func TestReadRefusesSeconds(t *testing.T) {
	_, err := Read(writeSplit(t, "user_id,parent_asin,rating,timestamp\nu1,i1,5.0,1700000000000\nu2,i2,5.0,1700000000\n"))
	if err == nil || !strings.Contains(err.Error(), "line 3") || !strings.Contains(err.Error(), "1700000000") ||
		!strings.Contains(err.Error(), "seconds") || !strings.Contains(err.Error(), "milliseconds") {
		t.Errorf("got %v, want line 3, its time, and that it looks like seconds where milliseconds are wanted", err)
	}
	if _, err := Read(writeSplit(t, "user_id,parent_asin,rating,timestamp\nu1,i1,5.0,100000000000\n")); err != nil {
		t.Errorf("1e11 ms: %v, want it read", err)
	}
}

// A time more than a day after the clock is refused with its line, as
// /v1/events refuses it: with a retention, one row years ahead would make
// every other event too old to keep (D099).
func TestReadRefusesTheFuture(t *testing.T) {
	const head = "user_id,parent_asin,rating,timestamp\nu1,i1,5.0,1700000000000\n"
	_, err := Read(writeSplit(t, head+"u2,i2,5.0,9751881600000\n"))
	if err == nil || !strings.Contains(err.Error(), "line 3") || !strings.Contains(err.Error(), "2279-01-10T00:00:00Z") {
		t.Errorf("got %v, want line 3 and its time in 2279", err)
	}
	if _, err := Read(writeSplit(t, fmt.Sprintf("%su2,i2,5.0,%d\n", head, time.Now().Add(23*time.Hour).UnixMilli()))); err != nil {
		t.Errorf("23 hours ahead: %v, want it read", err)
	}
}

// A row without a user or an item is refused, as the bundle's build refuses
// it, with the file, its line there, blank lines counted, and what is wanted
// (D088).
func TestReadRefusesNoUserOrItem(t *testing.T) {
	const head = "user_id,parent_asin,rating,timestamp\nu1,i1,5.0,1700000000000\n\n"
	for row, want := range map[string]string{
		",i2,5.0,1700000000000": "line 4: user_id is empty; want the user of the event",
		"u2,,5.0,1700000000000": "line 4: parent_asin is empty; want the item of the event",
	} {
		path := writeSplit(t, head+row+"\n")
		if rows, err := Read(path); err == nil || !strings.Contains(err.Error(), path+" "+want) {
			t.Errorf("%s: got %v, %v, want %s %s", row, rows, err, path, want)
		}
	}
}
