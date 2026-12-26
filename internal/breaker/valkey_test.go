package breaker

import (
	"context"
	"testing"
	"time"

	"github.com/sHyanorn/recserve/internal/history"
	"github.com/sHyanorn/recserve/internal/infratest"
)

// TestHistoryReadsBackSoonAfterValkey: once Valkey takes connections again,
// the gateway's history reads are served again within the client's retry
// of 100 ms, well within 500 ms. The reads come every 3.6 ms, as at 275
// requests a second, through a history store on the compose Valkey behind
// the test's proxy and a breaker with the gateway's settings. The proxy
// refuses connections for 2 s, then passes them just after the breaker, if
// it opened, failed a trial: the moment from which an open breaker would
// hold the reads back longest (docs/BENCHMARKS.md, M7, second set, F3).
func TestHistoryReadsBackSoonAfterValkey(t *testing.T) {
	const every, refuse, within = 3600 * time.Microsecond, 2 * time.Second, 500 * time.Millisecond
	proxy := infratest.NewProxy(t, infratest.ValkeyAddr(t))
	var opened, reopened bool
	b := New(Gateway, func(from, to string) {
		opened = opened || to == "open"
		reopened = reopened || from == "half-open" && to == "open"
	})
	store := Store{history.NewValkey(infratest.ValkeyClient(t, proxy.Addr()), 0), b}
	read := func() error {
		ctx, cancel := context.WithTimeout(context.Background(), 5*time.Millisecond)
		defer cancel()
		_, _, err := store.Before(ctx, "u", 1, 10)
		return err
	}
	// The client holds its connections once reads are served. A read past
	// its 5 ms on a busy machine is no fault of the store's.
	for served, start := 0, time.Now(); served < 50; time.Sleep(every) {
		if read() == nil {
			served++
		}
		if time.Since(start) > 10*time.Second {
			t.Fatalf("%d reads served in the 10 s before the proxy refused, want 50", served)
		}
	}
	proxy.Refuse()
	refused := time.Now()
	for time.Since(refused) < refuse || opened && !reopened {
		if read() == nil {
			t.Fatal("a read succeeded while the proxy refused connections")
		}
		reopened = reopened && time.Since(refused) >= refuse
		time.Sleep(every)
	}
	proxy.Pass()
	passed := time.Now()
	for read() != nil {
		if time.Since(passed) > 10*time.Second {
			t.Fatal("no read served within 10 s after the proxy passed connections again")
		}
		time.Sleep(every)
	}
	if took := time.Since(passed); took > within {
		t.Fatalf("first history read served %v after Valkey came back, want within %v (breaker opened: %v)", took.Round(time.Millisecond), within, opened)
	}
}
