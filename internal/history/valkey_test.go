package history

import (
	"context"
	"errors"
	"fmt"
	"math/rand/v2"
	"strings"
	"testing"
	"time"

	"github.com/valkey-io/valkey-go"

	"github.com/sHyanorn/recserve/internal/infratest"
)

// valkeyStores returns a source of empty stores on the test's Valkey: each
// has its own key prefix on one shared client, and the test's keys are
// deleted when it ends.
func valkeyStores(t *testing.T) func() Store {
	t.Helper()
	addr := infratest.ValkeyAddr(t)
	client := infratest.ValkeyClient(t, addr)
	root := fmt.Sprintf("test:%016x:", rand.Uint64())
	t.Cleanup(func() { // before the client is closed
		ctx := context.Background()
		err := client.Do(ctx, func(c valkey.Client) error {
			for cursor := uint64(0); ; {
				page, err := c.Do(ctx, c.B().Scan().Cursor(cursor).Match(root+"*").Count(1000).Build()).AsScanEntry()
				if err != nil {
					return err
				}
				if len(page.Elements) > 0 {
					if err := c.Do(ctx, c.B().Unlink().Key(page.Elements...).Build()).Error(); err != nil {
						return err
					}
				}
				if cursor = page.Cursor; cursor == 0 {
					return nil
				}
			}
		})
		if err != nil {
			t.Errorf("deleting the test's keys: %v", err)
		}
	})
	n := 0
	return func() Store {
		n++
		return &Valkey{c: client, prefix: fmt.Sprintf("%s%d:", root, n)}
	}
}

// An event time that a score cannot hold exactly is refused, not rounded.
func TestValkeyRefusesTimeBeyondMaxTS(t *testing.T) {
	s, ctx := valkeyStores(t)(), context.Background()
	for _, ts := range []int64{MaxTS + 1, -MaxTS - 1} {
		if err := s.Append(ctx, []Event{{ID: 1, User: "u", Item: "a", TS: 1}, {ID: 2, User: "u", Item: "b", TS: ts}}); err == nil {
			t.Fatalf("ts %d was stored", ts)
		}
	}
	if got, _, err := s.Before(ctx, "u", 10, 0); err != nil || len(got) != 0 {
		t.Fatalf("a refused batch stored %v, %v", got, err)
	}
}

// A store whose retention differs from the one recorded on the server fails
// CheckRetention, naming both; one with the same value, or with none
// recorded, passes, and a later record replaces the earlier (D082).
func TestValkeyChecksTheRecordedRetention(t *testing.T) {
	client := infratest.ValkeyClient(t, infratest.ValkeyAddr(t))
	ctx := context.Background()
	key := fmt.Sprintf("test:%016x:retention", rand.Uint64())
	t.Cleanup(func() { // before the client is closed
		if err := client.Do(ctx, func(c valkey.Client) error { return c.Do(ctx, c.B().Del().Key(key).Build()).Error() }); err != nil {
			t.Error(err)
		}
	})
	store := func(r time.Duration) *Valkey {
		return &Valkey{c: client, prefix: key + ":", retention: r.Milliseconds(), retentionKey: key}
	}
	if err := store(0).CheckRetention(ctx); err != nil {
		t.Fatalf("with none recorded: %v", err)
	}
	if err := store(time.Hour).RecordRetention(ctx); err != nil {
		t.Fatal(err)
	}
	if err := store(time.Hour).CheckRetention(ctx); err != nil {
		t.Fatalf("with the value recorded: %v", err)
	}
	for _, r := range []time.Duration{0, 2 * time.Hour} {
		err := store(r).CheckRetention(ctx)
		if !errors.Is(err, ErrOtherRetention) || !strings.Contains(err.Error(), fmt.Sprintf("%v here, 1h0m0s recorded", r)) {
			t.Fatalf("%v against 1h recorded: %v", r, err)
		}
	}
	if err := store(0).RecordRetention(ctx); err != nil {
		t.Fatal(err)
	}
	if err := store(0).CheckRetention(ctx); err != nil {
		t.Fatalf("0 recorded after 1h: %v", err)
	}
}
