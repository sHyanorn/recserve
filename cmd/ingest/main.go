// Command ingest applies the events topic to the user histories in Valkey
// (docs/DECISIONS.md D035). Several instances share the topic's partitions
// as one consumer group.
package main

import (
	"context"
	"errors"
	"flag"
	"fmt"
	"io"
	"log/slog"
	"net"
	"net/http"
	"os"
	"os/signal"
	"strings"
	"syscall"
	"time"

	"github.com/prometheus/client_golang/prometheus"
	"github.com/prometheus/client_golang/prometheus/collectors"
	"github.com/prometheus/client_golang/prometheus/promhttp"

	"github.com/sHyanorn/recserve/internal/events"
	"github.com/sHyanorn/recserve/internal/history"
	"github.com/sHyanorn/recserve/internal/ingest"
	"github.com/sHyanorn/recserve/internal/valkeyclient"
)

// purchasesLimit ends -purchases if the topic is not there. 10,000,000 events took 33 seconds.
const purchasesLimit = 10 * time.Minute

func main() {
	brokers := flag.String("kafka-brokers", "", "comma-separated Kafka brokers")
	valkeyAddr := flag.String("valkey-addr", "", "Valkey address of the user histories")
	group := flag.String("group", "ingest", "consumer group")
	addr := flag.String("addr", ":8082", "listen address of /metrics and /livez")
	sessionTimeout := flag.Duration("session-timeout", 10*time.Second, "time after which the group gives the partitions of a member that stopped without leaving to the others; the broker allows 6s to 5m by default")
	retention := flag.Duration("history-retention", 0, "how long a user's events are kept, by event time: each write deletes the user's events older than that before their newest and sets the history to expire that long after; the gateways' value. 0 keeps every event")
	purchases := flag.Int64("purchases", 0, "write the purchases that came since this time, in milliseconds since the Unix epoch, to the standard output as CSV, and end, as deploy/weekly.sh asks for them; needs -kafka-brokers alone")
	flag.Parse()
	if *retention < 0 {
		fmt.Fprintln(os.Stderr, "-history-retention must not be negative")
		os.Exit(2)
	}
	log := slog.New(slog.NewJSONHandler(os.Stderr, nil))
	var err error
	if *purchases > 0 {
		err = writePurchases(log, *brokers, *purchases, os.Stdout)
	} else {
		err = run(log, *brokers, *valkeyAddr, *group, *addr, *sessionTimeout, *retention)
	}
	if err != nil {
		log.Error("ingest stopped", "err", err)
		os.Exit(1)
	}
}

// writePurchases is -purchases with since, in milliseconds since the Unix
// epoch, and out for the standard output.
func writePurchases(log *slog.Logger, brokers string, since int64, out io.Writer) error {
	ctx, cancel := context.WithTimeout(context.Background(), purchasesLimit)
	defer cancel()
	return events.WritePurchases(ctx, strings.Split(brokers, ","), events.Topic, time.UnixMilli(since), out, log)
}

func run(log *slog.Logger, brokers, valkeyAddr, group, addr string, sessionTimeout, retention time.Duration) error {
	if brokers == "" || valkeyAddr == "" {
		return errors.New("-kafka-brokers and -valkey-addr are required")
	}
	vk, err := valkeyclient.New(valkeyAddr)
	if err != nil {
		return err
	}
	defer vk.Close()
	store := history.NewValkey(vk, retention)
	ctx, stop := signal.NotifyContext(context.Background(), syscall.SIGINT, syscall.SIGTERM)
	defer stop()
	// For the gateways to check at their start (D082). A full Valkey
	// refuses it; ingest goes on and retries the events until it has room
	// (D035).
	if err := store.RecordRetention(ctx); err != nil {
		log.Warn("-history-retention not recorded in Valkey", "err", err)
	}
	c, err := ingest.New(ctx, ingest.Config{Brokers: strings.Split(brokers, ","), Group: group, Topic: events.Topic, Store: store, Log: log, SessionTimeout: sessionTimeout})
	if err != nil {
		return err
	}
	defer c.Close() // commits what is applied and leaves the group

	reg := prometheus.NewRegistry()
	reg.MustRegister(append(c.Collectors(), collectors.NewGoCollector(), collectors.NewProcessCollector(collectors.ProcessCollectorOpts{}))...)
	mux := http.NewServeMux()
	mux.HandleFunc("GET /livez", func(w http.ResponseWriter, _ *http.Request) { w.WriteHeader(http.StatusOK) })
	mux.Handle("GET /metrics", promhttp.HandlerFor(reg, promhttp.HandlerOpts{}))
	ln, err := net.Listen("tcp", addr)
	if err != nil {
		return err
	}
	srv := &http.Server{Handler: mux, ReadHeaderTimeout: 5 * time.Second}
	go func() {
		if err := srv.Serve(ln); !errors.Is(err, http.ErrServerClosed) {
			log.Error("metrics listener stopped", "err", err)
		}
	}()
	log.Info("consuming", "topic", events.Topic, "group", group, "addr", addr)
	err = c.Run(ctx)
	if cerr := srv.Close(); cerr != nil {
		log.Warn("closing the metrics listener", "err", cerr)
	}
	if errors.Is(err, context.Canceled) {
		return nil
	}
	return err
}
