package main

import (
	"context"
	"errors"
	"fmt"
	"log/slog"
	"math"
	"sync/atomic"
	"time"

	"github.com/sHyanorn/recserve/internal/events"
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
func (s *lateStore) Before(ctx context.Context, user string, ts int64, n int) ([]string, []int64, error) {
	if !s.caughtUp.Load() {
		return nil, nil, errLate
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
		_, _, err := v.Before(ctx, "", 0, 1)
		return err
	}
	return v.CheckRetention(ctx)
}

// wrongSetting reports whether err comes from a wrong setting, which no waiting
// mends.
func wrongSetting(err error) bool {
	return errors.Is(err, history.ErrOtherRetention) || errors.Is(err, valkeyclient.ErrRefused)
}

// topicReader reads the events topic into the stream state: up to the ends
// the topic has at the start before the gateway serves, then every record. If
// no broker answers at the start, it does the first part while the gateway
// serves, as soon as one does (D103).
type topicReader struct {
	open     func(context.Context) (*events.Tail, error)
	tail     atomic.Pointer[events.Tail] // nil until a broker has answered
	caughtUp atomic.Bool                 // the state holds the records up to those ends
}

// catchUp opens the topic, unless it is open, and gives take its records up to
// the ends it has then. After an error it can be called again.
func (r *topicReader) catchUp(ctx context.Context, take func([]events.Event, int)) error {
	tail := r.tail.Load()
	if tail == nil {
		ctx, cancel := context.WithTimeout(ctx, time.Minute) // for the topic to exist
		defer cancel()
		var err error
		if tail, err = r.open(ctx); err != nil {
			return err
		}
		r.tail.Store(tail)
	}
	if err := tail.CatchUp(ctx, take); err != nil {
		return err
	}
	r.caughtUp.Store(true)
	return nil
}

// run catches up if the start could not, calls late then, and gives take
// every later record until ctx ends. While the gateway serves no error stops
// it: the answers say what they lack, and the log says why.
func (r *topicReader) run(ctx context.Context, log *slog.Logger, take func([]events.Event, int), late func()) {
	start, last := time.Now(), ""
	for !r.caughtUp.Load() {
		err := r.catchUp(ctx, take)
		switch {
		case ctx.Err() != nil:
			return
		case err == nil:
			log.Info("the events topic is read, the stream state holds its events from now on", "after", time.Since(start))
			late()
			continue
		case err.Error() != last:
			last = err.Error()
			log.Warn("the events topic cannot be read; trying again", "err", err)
		}
		select {
		case <-ctx.Done():
			return
		case <-time.After(time.Second):
		}
	}
	_ = r.tail.Load().Run(ctx, take) //nolint:errcheck // the context's error
}

// behind reports whether the state lacks records that the topic held at the
// start.
func (r *topicReader) behind() bool { return !r.caughtUp.Load() }

// Whole implements topicRead. It is true before the topic is read, when the
// answers say that the state lacks it.
func (r *topicReader) Whole() bool { return r.behind() || r.tail.Load().Whole() }

// Complete implements topicRead, once the topic is read.
func (r *topicReader) Complete() time.Time { return r.tail.Load().Complete() }

// read returns what of gives of the open topic, or NaN before a broker has
// answered.
func (r *topicReader) read(of func(*events.Tail) float64) float64 {
	if tail := r.tail.Load(); tail != nil {
		return of(tail)
	}
	return math.NaN()
}

// close closes the connections; run must have returned.
func (r *topicReader) close() {
	if tail := r.tail.Load(); tail != nil {
		tail.Close()
	}
}
