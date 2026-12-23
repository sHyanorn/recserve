package main

import (
	"context"
	"errors"
	"fmt"
	"log/slog"
	"sync/atomic"
	"time"

	"github.com/sHyanorn/recserve/internal/history"
	"github.com/sHyanorn/recserve/internal/valkeyclient"
)

// errLate is the error of a call on a lateStore that has not caught up. It is
// an ErrNoConnection, since the call costs no wait and says nothing about
// Valkey to the circuit breaker.
var errLate = fmt.Errorf("%w since the start, or its histories are being checked and loaded", valkeyclient.ErrNoConnection)

// lateStore is the history store of a gateway that started while Valkey could
// not be reached (D097). Until catchUp has made the checks of a start and
// loaded the -preload files, its calls fail, so that no answer comes from
// histories that are kept for another span or lack those files.
type lateStore struct {
	history.Store
	caughtUp atomic.Bool
}

// Append implements history.Store.
func (s *lateStore) Append(ctx context.Context, events []history.Event) error {
	if !s.caughtUp.Load() {
		return errLate
	}
	return s.Store.Append(ctx, events)
}

// Before implements history.Store.
func (s *lateStore) Before(ctx context.Context, user string, ts int64, n int) ([]string, error) {
	if !s.caughtUp.Load() {
		return nil, errLate
	}
	return s.Store.Before(ctx, user, ts, n)
}

// catchUp waits for Valkey, does what a start does with it and lets the calls
// through. It returns an error that stops the start, as another
// -history-retention than ingest's, and tries again after every other. It
// ends with ctx.
func (s *lateStore) catchUp(ctx context.Context, log *slog.Logger, kafka bool, files []string) error {
	start, last := time.Now(), ""
	for {
		err := checkValkey(ctx, s.Store.(*history.Valkey), kafka)
		for _, path := range files {
			if err == nil {
				_, _, err = preloadHistory(ctx, s.Store, nil, path, startChunk)
			}
		}
		switch {
		case ctx.Err() != nil:
			return nil
		case err == nil:
			s.caughtUp.Store(true)
			log.Info("Valkey reached, the histories are read from now on", "after", time.Since(start), "files", files)
			return nil
		case wrongSetting(err):
			return err
		}
		if msg := err.Error(); msg != last && !errors.Is(err, valkeyclient.ErrNoConnection) {
			log.Warn("the histories in Valkey could not be checked and loaded; trying again", "err", err)
			last = msg
		}
		select {
		case <-ctx.Done():
			return nil
		case <-time.After(time.Second):
		}
	}
}

// checkValkey checks what a start needs of Valkey: that it can be read
// and, with Kafka, where ingest writes the histories that the gateway reads,
// that both keep them for one span (D082).
func checkValkey(ctx context.Context, v *history.Valkey, kafka bool) error {
	ctx, cancel := context.WithTimeout(ctx, 5*time.Second)
	defer cancel()
	if !kafka {
		// A read, since PING fails with writes when Valkey cannot save a snapshot.
		_, err := v.Before(ctx, "", 0, 1)
		return err
	}
	return v.CheckRetention(ctx)
}

// wrongSetting reports whether err comes from a wrong setting, which no waiting
// mends.
func wrongSetting(err error) bool {
	return errors.Is(err, history.ErrOtherRetention) || errors.Is(err, valkeyclient.ErrRefused)
}
