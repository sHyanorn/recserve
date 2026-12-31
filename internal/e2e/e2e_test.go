// Package e2e runs the gateway, ingest and annshard binaries, most tests
// against the compose Kafka and Valkey (make e2e). Some of its tests pause
// Valkey, kill it or stop Kafka, which would fail every other test that
// uses them, so the package runs only with RECSERVE_E2E=1, on its own. With
// RECSERVE_E2E_TAG set, each process runs in its image of make images,
// recserve/<name>:<tag>, instead of a binary built here.
package e2e

import (
	"bytes"
	"cmp"
	"compress/gzip"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"math/rand/v2"
	"net"
	"net/http"
	"os"
	"os/exec"
	"path/filepath"
	"regexp"
	"slices"
	"strings"
	"sync"
	"syscall"
	"testing"
	"time"

	"github.com/valkey-io/valkey-go"

	"github.com/sHyanorn/recserve/internal/bundle"
	"github.com/sHyanorn/recserve/internal/bundle/bundletest"
	"github.com/sHyanorn/recserve/internal/dataset"
	"github.com/sHyanorn/recserve/internal/events"
	"github.com/sHyanorn/recserve/internal/fresh"
	"github.com/sHyanorn/recserve/internal/history"
	"github.com/sHyanorn/recserve/internal/infratest"
	rec "github.com/sHyanorn/recserve/internal/recommend"
	"github.com/sHyanorn/recserve/internal/shard"
)

const composeFile = "../../deploy/compose.yaml"

// t0 is a time in milliseconds, 2023-11-14, which the events' times follow.
const t0 = 1_700_000_000_000

var (
	// bin holds the built binaries; empty without RECSERVE_E2E or with
	// RECSERVE_E2E_TAG.
	bin string
	// tag names the images to run, if set.
	tag = os.Getenv("RECSERVE_E2E_TAG")
)

func TestMain(m *testing.M) {
	os.Exit(func() int {
		if os.Getenv("RECSERVE_E2E") == "" || tag != "" {
			return m.Run()
		}
		dir, err := os.MkdirTemp("", "recserve-e2e")
		if err != nil {
			fmt.Fprintln(os.Stderr, err)
			return 1
		}
		defer os.RemoveAll(dir) //nolint:errcheck // a leftover temporary directory
		if out, err := exec.Command("go", "build", "-o", dir, "../../cmd/gateway", "../../cmd/ingest", "../../cmd/annshard").CombinedOutput(); err != nil {
			fmt.Fprintf(os.Stderr, "go build: %v\n%s", err, out)
			return 1
		}
		bin = dir
		return m.Run()
	}())
}

func need(t *testing.T) {
	t.Helper()
	if os.Getenv("RECSERVE_E2E") == "" {
		t.Skip("RECSERVE_E2E is not set")
	}
}

// start runs a built binary, or its image, until the test ends; its output
// is logged if the test fails.
func start(t *testing.T, name string, args ...string) *exec.Cmd {
	t.Helper()
	var out bytes.Buffer
	cmd := exec.Command(filepath.Join(bin, name), args...)
	if tag != "" {
		// On the host's network, as the user running the test, with the
		// temporary directories, where the tests put their bundles, at their
		// own paths. docker passes its signals on to the process, all but
		// SIGKILL, which kill sends with docker kill.
		tmp := os.TempDir()
		cmd = exec.Command("docker", append([]string{"run", "--name", id("e2e-" + name), "--rm", "--network", "host",
			"--user", fmt.Sprintf("%d:%d", os.Getuid(), os.Getgid()), "-v", tmp + ":" + tmp + ":ro", "recserve/" + name + ":" + tag}, args...)...)
	}
	cmd.Stdout, cmd.Stderr = &out, &out
	if err := cmd.Start(); err != nil {
		t.Fatal(err)
	}
	t.Cleanup(func() {
		kill(cmd)
		if t.Failed() {
			t.Logf("%s %s:\n%s", name, strings.Join(args, " "), out.String())
		}
	})
	return cmd
}

// kill ends a process as a crash would, with SIGKILL, and waits for it.
func kill(cmd *exec.Cmd) {
	if tag != "" {
		exec.Command("docker", "kill", cmd.Args[3]).Run() //nolint:errcheck // it has exited already; Args[3] is the container's name
	}
	cmd.Process.Kill() //nolint:errcheck // it has exited already
	cmd.Wait()         //nolint:errcheck // killed
}

// terminate stops a process as a rollout does, with SIGTERM, and fails the
// test unless it exits with status 0 within limit.
func terminate(t *testing.T, cmd *exec.Cmd, limit time.Duration) {
	t.Helper()
	if err := cmd.Process.Signal(syscall.SIGTERM); err != nil {
		t.Fatal(err)
	}
	exited := make(chan error, 1)
	go func() { exited <- cmd.Wait() }()
	select {
	case err := <-exited:
		if err != nil {
			t.Fatalf("%s after SIGTERM: %v", cmd.Path, err)
		}
	case <-time.After(limit):
		cmd.Process.Kill() //nolint:errcheck // it may have exited just now
		t.Fatalf("%s still running %v after SIGTERM, then killed: %v", cmd.Path, limit, <-exited)
	}
}

// lastPort is the last port freeAddr tried. It starts at random, so that two
// runs on one machine seldom try the same ones.
var lastPort = 20_000 + rand.IntN(10_000)

// freeAddr returns a loopback address that nothing listens on, another at each
// call. Its port is below those that the system gives to outgoing connections
// and to listeners on port 0, so that none of them takes it before the program
// it is for listens there (D178).
func freeAddr(t *testing.T) string {
	t.Helper()
	for range 1000 {
		lastPort++
		addr := fmt.Sprint("127.0.0.1:", lastPort)
		if ln, err := net.Listen("tcp", addr); err == nil {
			ln.Close() //nolint:errcheck // only its address is used
			return addr
		}
	}
	t.Fatalf("no free port in the 1,000 up to %d", lastPort)
	return ""
}

func TestFreeAddrIsNotGivenAway(t *testing.T) {
	ports, err := os.ReadFile("/proc/sys/net/ipv4/ip_local_port_range")
	if err != nil {
		t.Skip(err)
	}
	var lowest int
	if _, err := fmt.Sscan(string(ports), &lowest); err != nil {
		t.Fatal(err)
	}
	seen := map[string]bool{}
	for range 100 {
		addr := freeAddr(t)
		a, err := net.ResolveTCPAddr("tcp", addr)
		if err != nil {
			t.Fatal(err)
		}
		if a.Port >= lowest || seen[addr] {
			t.Fatalf("freeAddr gave %s, which it gave before or the system may give away: its ports are %s", addr, ports)
		}
		seen[addr] = true
	}
}

// eventually polls ok until it is true, and fails the test after limit.
func eventually(t *testing.T, limit time.Duration, what string, ok func() bool) {
	t.Helper()
	for deadline := time.Now().Add(limit); !ok(); time.Sleep(50 * time.Millisecond) {
		if time.Now().After(deadline) {
			t.Fatalf("after %v: %s", limit, what)
		}
	}
}

func up(url string) bool {
	resp, err := http.Get(url)
	if err != nil {
		return false
	}
	resp.Body.Close() //nolint:errcheck // only the status is used
	return resp.StatusCode == http.StatusOK
}

// gateway starts a gateway on the compose services with the test bundle
// and returns its URL once it is ready. It deletes the -history-retention
// ingest records in Valkey first, which a test that starts its ingest after
// the gateway would find left by an earlier run (D082).
func gateway(t *testing.T) string {
	t.Helper()
	clearRetention(t)
	url, _ := startGateway(t, "-bundle", bundletest.Write(t))
	return url
}

// clearRetention deletes the -history-retention ingest records in Valkey.
func clearRetention(t *testing.T) {
	t.Helper()
	client := infratest.ValkeyClient(t, infratest.ValkeyAddr(t))
	ctx := context.Background()
	if err := client.Do(ctx, func(c valkey.Client) error { return c.Do(ctx, c.B().Del().Key("history-retention").Build()).Error() }); err != nil {
		t.Fatal(err)
	}
}

// startGateway starts a gateway on the compose services with args added to
// its flags, and returns its URL and process once it is ready. Its history
// budget is 100 ms: the client opens a connection within the budget of the
// request that first uses it, and at the default of 3 ms that request may
// be degraded.
func startGateway(t *testing.T, args ...string) (string, *exec.Cmd) {
	t.Helper()
	addr := freeAddr(t)
	cmd := start(t, "gateway", append([]string{"-addr", addr, "-admin-addr", "", "-valkey-addr", infratest.ValkeyAddr(t),
		"-kafka-brokers", strings.Join(infratest.KafkaBrokers(t), ","), "-events-timeout", "1s", "-budget-history", "100ms"}, args...)...)
	url := "http://" + addr
	eventually(t, 20*time.Second, "the gateway is not ready", func() bool { return up(url + "/readyz") })
	return url, cmd
}

// ingest starts an ingest consumer of the group, with args added to its
// flags, and returns it once it serves, which is after the topic it
// created takes records.
func ingest(t *testing.T, group string, args ...string) *exec.Cmd {
	t.Helper()
	addr := freeAddr(t)
	cmd := start(t, "ingest", append([]string{"-addr", addr, "-group", group, "-session-timeout", "6s",
		"-valkey-addr", infratest.ValkeyAddr(t), "-kafka-brokers", strings.Join(infratest.KafkaBrokers(t), ",")}, args...)...)
	eventually(t, 30*time.Second, "ingest is not live", func() bool { return up("http://" + addr + "/livez") })
	return cmd
}

type response struct {
	Items    []rec.Item `json:"items"`
	Degraded []string   `json:"degraded"`
	Accepted int        `json:"accepted"`
}

func (r response) has(item string) bool {
	return slices.ContainsFunc(r.Items, func(i rec.Item) bool { return i.ID == item })
}

func post(t *testing.T, url string, body any) (int, response) {
	t.Helper()
	b, err := json.Marshal(body)
	if err != nil {
		t.Fatal(err)
	}
	resp, err := http.Post(url, "application/json", bytes.NewReader(b))
	if err != nil {
		t.Fatal(err)
	}
	defer resp.Body.Close() //nolint:errcheck // read to its end below
	var out response
	if err := json.NewDecoder(resp.Body).Decode(&out); err != nil && resp.StatusCode < 300 {
		t.Fatal(err)
	}
	return resp.StatusCode, out
}

func recommend(t *testing.T, gw, user string, recent ...string) (int, response) {
	t.Helper()
	return post(t, gw+"/v1/recommend", map[string]any{"user_id": user, "k": bundletest.Items, "recent": recent})
}

func compose(t *testing.T, args ...string) {
	t.Helper()
	if out, err := exec.Command("docker", append([]string{"compose", "-f", composeFile}, args...)...).CombinedOutput(); err != nil {
		t.Fatalf("docker compose %s: %v\n%s", strings.Join(args, " "), err, out)
	}
}

// killValkey ends Valkey with SIGKILL and waits until Docker lists it as
// stopped, some milliseconds after the kill returns: an `up` before that takes
// it for running and leaves it down.
const killValkey = `docker compose kill valkey && while [ -n "$(docker compose ps --status running -q valkey)" ]; do sleep 0.1; done`

func composeKillValkey(t *testing.T) {
	t.Helper()
	cmd := exec.Command("bash", "-c", killValkey)
	cmd.Dir = filepath.Dir(composeFile)
	if out, err := cmd.CombinedOutput(); err != nil {
		t.Fatalf("%s: %v\n%s", killValkey, err, out)
	}
}

// project returns a function that runs a command of bash in a directory with
// deploy/compose.yaml and override beside it, as a project of its own, and one
// that runs it and wants it to succeed. The project ends with the test.
func project(t *testing.T, override string) (try func(string) (string, error), sh func(string) string) {
	t.Helper()
	file, err := os.ReadFile(composeFile)
	if err != nil {
		t.Fatal(err)
	}
	dir, name := t.TempDir(), id("e2e")
	if err := errors.Join(os.WriteFile(filepath.Join(dir, "compose.yaml"), file, 0o600),
		os.WriteFile(filepath.Join(dir, "compose.override.yaml"), []byte(override), 0o600)); err != nil {
		t.Fatal(err)
	}
	try = func(command string) (string, error) {
		cmd := exec.Command("bash", "-c", command)
		cmd.Dir, cmd.Env = dir, append(os.Environ(), "COMPOSE_PROJECT_NAME="+name)
		out, err := cmd.CombinedOutput()
		return strings.TrimSpace(string(out)), err
	}
	sh = func(command string) string {
		t.Helper()
		out, err := try(command)
		if err != nil {
			t.Fatalf("%s: %v\n%s", command, err, out)
		}
		return out
	}
	t.Cleanup(func() { sh("docker compose down -v --remove-orphans") })
	return try, sh
}

func id(prefix string) string { return fmt.Sprintf("%s-%016x", prefix, rand.Uint64()) }

func valkeyStore(t *testing.T) *history.Valkey {
	t.Helper()
	addr := infratest.ValkeyAddr(t)
	return history.NewValkey(infratest.ValkeyClient(t, addr), 0)
}

// An event sent to /v1/events goes through Kafka and ingest into Valkey,
// and a later /v1/recommend sees it: the item leaves the user's
// recommendations. The 202 does not promise when (D034), so the test polls.
func TestEventReachesRecommend(t *testing.T) {
	need(t)
	gw := gateway(t)
	ingest(t, id("e2e"))
	user := id("u")
	if code, resp := recommend(t, gw, user); code != http.StatusOK || !resp.has("item3") || len(resp.Degraded) != 0 {
		t.Fatalf("before the event: %d %+v", code, resp)
	}
	event := events.Event{UserID: user, ItemID: "item3", TS: t0 + 1, Kind: "view"}
	if code, resp := post(t, gw+"/v1/events", map[string]any{"events": []events.Event{event}}); code != http.StatusAccepted || resp.Accepted != 1 {
		t.Fatalf("/v1/events: %d %+v", code, resp)
	}
	eventually(t, 30*time.Second, "the event did not reach /v1/recommend", func() bool {
		code, resp := recommend(t, gw, user)
		if code != http.StatusOK || len(resp.Degraded) != 0 {
			t.Fatalf("%d %+v", code, resp)
		}
		return !resp.has("item3") && len(resp.Items) > 0
	})
}

// Purchases sent as they happen, and then held too by the newer export that
// a restarted gateway preloads, count once: the score of each own item stays
// the number of the user's purchases of it (D094).
func TestOwnScoreIsTheNumberOfPurchases(t *testing.T) {
	need(t)
	ingest(t, id("e2e"))
	dir, user := bundletest.Write(t), id("u")
	var bought []events.Event
	for i, item := range []string{"item3", "item5", "item3", "item8", "item3", "item5"} {
		bought = append(bought, events.Event{UserID: user, ItemID: item, TS: t0 + int64(1+i), Kind: "purchase"})
	}
	want := []rec.Item{{ID: "item3", Score: 3, Own: true}, {ID: "item5", Score: 2, Own: true}, {ID: "item8", Score: 1, Own: true}}
	own := func(gw string) []rec.Item {
		code, resp := post(t, gw+"/v1/recommend", map[string]any{"user_id": user, "k": bundletest.Items, "own": 3})
		if code != http.StatusOK || len(resp.Degraded) != 0 {
			t.Fatalf("%d %+v", code, resp)
		}
		return slices.DeleteFunc(resp.Items, func(i rec.Item) bool { return !i.Own })
	}
	gw, cmd := startGateway(t, "-bundle", dir)
	if code, resp := post(t, gw+"/v1/events", map[string]any{"events": bought}); code != http.StatusAccepted {
		t.Fatalf("/v1/events: %d %+v", code, resp)
	}
	eventually(t, 30*time.Second, "the purchases did not reach /v1/recommend", func() bool { return slices.Equal(own(gw), want) })
	terminate(t, cmd, 20*time.Second)
	gw, _ = startGateway(t, "-bundle", dir, "-preload", writeSplit(t, bought))
	if got := own(gw); !slices.Equal(got, want) {
		t.Fatalf("after a restart with an export that holds the purchases: %v, want %v", got, want)
	}
}

// Ingest is killed with SIGKILL at random moments while events arrive, and
// started again in the same group. In the end every user's history in
// Valkey is the one of each produced event applied once (property 9, on
// the binaries).
func TestIngestKilledAndRestarted(t *testing.T) {
	need(t)
	const (
		users, batches, perBatch = 12, 60, 40
		kills                    = 5
	)
	seed := rand.Uint64()
	t.Log("seed", seed)
	r := rand.New(rand.NewPCG(seed, 9))
	gw := gateway(t)
	group, prefix := id("e2e"), id("k")
	want := history.NewMemory(0)
	var sent []events.Event
	ctx := context.Background()

	var wg sync.WaitGroup
	defer wg.Wait()
	produced := make(chan struct{})
	wg.Go(func() {
		defer close(produced)
		for range batches {
			batch := make([]events.Event, perBatch)
			for i := range batch {
				if len(sent) > 0 && r.IntN(4) == 0 {
					batch[i] = sent[r.IntN(len(sent))] // an event sent before
					continue
				}
				batch[i] = events.Event{
					UserID: fmt.Sprint(prefix, "-", r.IntN(users)), ItemID: fmt.Sprint("item", 1+r.IntN(bundletest.Items+2)),
					TS: t0 + int64(1+r.IntN(200)), Kind: "view",
				}
			}
			sent = append(sent, batch...)
			hist := make([]history.Event, len(batch))
			for i, e := range batch {
				hist[i] = e.History()
			}
			if err := want.Append(ctx, hist); err != nil {
				t.Error(err)
				return
			}
			if code, resp := post(t, gw+"/v1/events", map[string]any{"events": batch}); code != http.StatusAccepted {
				t.Errorf("/v1/events: %d %+v", code, resp)
				return
			}
			time.Sleep(400 * time.Millisecond)
		}
	})
	// A restarted member waits up to the session timeout of 6 s for the
	// group to drop the killed one, so the kills fall both into that wait
	// and into the consuming.
	kr := rand.New(rand.NewPCG(seed, 10))
	for range kills {
		cmd := ingest(t, group)
		time.Sleep(time.Duration(500+kr.IntN(8000)) * time.Millisecond)
		kill(cmd)
	}
	<-produced
	if t.Failed() {
		return
	}
	ingest(t, group)
	store := valkeyStore(t)
	eventually(t, 90*time.Second, "a history differs from the one of each event applied once", func() bool {
		for u := range users {
			user := fmt.Sprint(prefix, "-", u)
			w, _, err := want.Before(ctx, user, history.MaxTS, 0)
			if err != nil {
				t.Fatal(err)
			}
			got, _, err := store.Before(ctx, user, history.MaxTS, 0)
			if err != nil {
				t.Fatal(err)
			}
			if !slices.Equal(got, w) {
				return false
			}
		}
		return true
	})
}

// An ingest killed with SIGKILL and started again without -session-timeout
// applies events within 25 s: the group waits for the killed one no longer
// than the default of 10 s (D098).
func TestIngestStartedAgainAfterAKill(t *testing.T) {
	need(t)
	gw := gateway(t)
	store, group, user := valkeyStore(t), id("e2e"), id("u")
	run := func() *exec.Cmd {
		return start(t, "ingest", "-addr", freeAddr(t), "-group", group,
			"-valkey-addr", infratest.ValkeyAddr(t), "-kafka-brokers", strings.Join(infratest.KafkaBrokers(t), ","))
	}
	applied := func(n int, limit time.Duration) {
		t.Helper()
		if code, resp := post(t, gw+"/v1/events", map[string]any{"events": []events.Event{{UserID: user, ItemID: "item3", TS: t0 + int64(n)}}}); code != http.StatusAccepted {
			t.Fatalf("/v1/events: %d %+v", code, resp)
		}
		eventually(t, limit, fmt.Sprintf("event %d is not in the history", n), func() bool {
			got, _, err := store.Before(context.Background(), user, history.MaxTS, 0)
			return err == nil && len(got) == n
		})
	}
	cmd := run()
	applied(1, 30*time.Second)
	kill(cmd)
	run()
	applied(2, 25*time.Second)
}

// A gateway started while Valkey reads its snapshot, when it answers every
// command with LOADING, serves without the histories, and reads them once
// they are all there, those of its -preload file too; with ingest's
// -history-retention in the snapshot and another of its own it stops then,
// as at a start on a whole Valkey. One that refuses writes for want of a
// snapshot is read from the start (D097).
func TestGatewayStartsWhileValkeyLoads(t *testing.T) {
	need(t)
	// Each key takes 1.5 ms to load, so 4,000 take 6 s. Its snapshot goes to
	// /tmp, as /data is the volume of the Valkey of the other tests.
	addr, name := freeAddr(t), id("e2e-valkey")
	compose(t, "run", "-d", "--no-deps", "--name", name, "-p", addr+":6379", "valkey", "valkey-server", "--dir", "/tmp", "--save", "", "--key-load-delay", "1500", "--loading-process-events-interval-bytes", "1024")
	t.Cleanup(func() { exec.Command("docker", "rm", "-f", "-v", name).Run() }) //nolint:errcheck // nothing is left to use it
	docker := func(args ...string) string {
		t.Helper()
		out, err := exec.Command("docker", args...).CombinedOutput()
		if err != nil {
			t.Fatalf("docker %s: %v\n%s", strings.Join(args, " "), err, out)
		}
		return string(out)
	}
	eventually(t, 20*time.Second, "Valkey does not answer", func() bool {
		out, err := exec.Command("docker", "exec", name, "valkey-cli", "ping").Output()
		return err == nil && strings.Contains(string(out), "PONG")
	})
	docker("exec", name, "valkey-cli", "eval", "for i=1,4000 do server.call('set', 'k'..i, 1) end", "0")
	docker("exec", name, "valkey-cli", "set", "history-retention", "86400000")
	docker("exec", name, "valkey-cli", "save")
	dir, user := bundletest.Write(t), id("u")
	file := writeSplit(t, []events.Event{{UserID: user, ItemID: "item3", TS: t0 + 1}})

	docker("restart", name)
	eventually(t, 5*time.Second, "Valkey does not answer LOADING", func() bool {
		out, _ := exec.Command("docker", "exec", name, "valkey-cli", "ping").CombinedOutput() //nolint:errcheck // the output tells
		return strings.Contains(string(out), "LOADING")
	})
	other := start(t, "gateway", "-addr", freeAddr(t), "-admin-addr", "", "-bundle", dir, "-valkey-addr", addr,
		"-kafka-brokers", strings.Join(infratest.KafkaBrokers(t), ","), "-history-retention", "8760h")
	gwAddr := freeAddr(t)
	start(t, "gateway", "-addr", gwAddr, "-admin-addr", "", "-bundle", dir, "-valkey-addr", addr, "-preload", file, "-budget-history", "100ms")
	gw := "http://" + gwAddr
	eventually(t, 20*time.Second, "the gateway is not ready", func() bool { return up(gw + "/readyz") })
	if code, resp := recommend(t, gw, user); code != http.StatusOK || !slices.Equal(resp.Degraded, []string{"history_unavailable", "stock_unavailable"}) {
		t.Fatalf("while Valkey loads: %d %+v", code, resp)
	}
	eventually(t, 30*time.Second, "the histories are not read once Valkey has loaded", func() bool {
		code, resp := recommend(t, gw, user)
		if code != http.StatusOK || len(resp.Degraded) == 0 && resp.has("item3") {
			t.Fatalf("%d %+v; want item3, which the -preload file holds, left out of every whole answer", code, resp)
		}
		return len(resp.Degraded) == 0
	})
	exited := make(chan error, 1)
	go func() { exited <- other.Wait() }()
	select {
	case err := <-exited:
		const want = "-history-retention differs from ingest's: 8760h0m0s here, 24h0m0s recorded"
		if out := other.Stdout.(*bytes.Buffer).String(); err == nil || !strings.Contains(out, want) {
			t.Fatalf("the gateway with another retention exited with %v, output %q; want %q", err, out, want)
		}
	case <-time.After(20 * time.Second):
		t.Fatal("the gateway with another retention still runs")
	}

	// A Valkey that cannot save a snapshot, as with a full disk, refuses
	// writes and PING and goes on answering reads, which are all this start needs.
	docker("exec", "-u", "root", name, "sh", "-c", "chown root /tmp && chmod 755 /tmp")
	docker("exec", name, "valkey-cli", "config", "set", "save", "1 1")
	eventually(t, 20*time.Second, "Valkey takes writes without a snapshot", func() bool {
		out, _ := exec.Command("docker", "exec", name, "valkey-cli", "set", "k1", "2").CombinedOutput() //nolint:errcheck // the output tells
		return strings.Contains(string(out), "MISCONF")
	})
	gwAddr = freeAddr(t)
	start(t, "gateway", "-addr", gwAddr, "-admin-addr", "", "-bundle", dir, "-valkey-addr", addr, "-budget-history", "100ms")
	gw = "http://" + gwAddr
	eventually(t, 20*time.Second, "the gateway is not ready", func() bool { return up(gw + "/readyz") })
	if code, resp := recommend(t, gw, user); code != http.StatusOK || len(resp.Degraded) > 0 || resp.has("item3") {
		t.Fatalf("while Valkey refuses writes: %d %+v; want a whole answer without item3", code, resp)
	}
}

// While Valkey is paused, the gateway answers every request with 200 from
// the request's recent items, reports history_unavailable, and does not
// wait for Valkey; after it, requests use the stored history again
// (property 10, on the binary).
func TestValkeyPaused(t *testing.T) {
	need(t)
	gw := gateway(t)
	user := id("u")
	store := valkeyStore(t)
	if err := store.Append(context.Background(), []history.Event{{ID: 1, User: user, Item: "item3", TS: 1}}); err != nil {
		t.Fatal(err)
	}
	stored := func() bool {
		code, resp := recommend(t, gw, user)
		if code != http.StatusOK {
			t.Fatalf("%d %+v", code, resp)
		}
		return len(resp.Degraded) == 0 && !resp.has("item3") && resp.has("item5")
	}
	if !stored() {
		t.Fatal("before the pause the stored history is not used")
	}
	compose(t, "pause", "valkey")
	paused := true
	t.Cleanup(func() {
		if paused {
			compose(t, "unpause", "valkey")
		}
	})
	for i := range 40 {
		begin := time.Now()
		code, resp := recommend(t, gw, user, "item5")
		took := time.Since(begin)
		if code != http.StatusOK || !slices.Contains(resp.Degraded, "history_unavailable") || resp.has("item5") || !resp.has("item3") {
			t.Fatalf("request %d while paused: %d %+v", i, code, resp)
		}
		if took > time.Second {
			t.Fatalf("request %d while paused took %v", i, took)
		}
	}
	compose(t, "unpause", "valkey")
	paused = false
	eventually(t, 20*time.Second, "the stored history is not used again", stored)
}

// stockGateways returns a function that starts a gateway on the bundle, on an
// empty list of items out of stock, which it deletes after the test.
func stockGateways(t *testing.T, bundle string) func() (gw, admin string, cmd *exec.Cmd) {
	t.Helper()
	forget := func() {
		client, ctx := infratest.ValkeyClient(t, infratest.ValkeyAddr(t)), context.Background()
		if err := client.Do(ctx, func(c valkey.Client) error { return c.Do(ctx, c.B().Del().Key("out-of-stock").Build()).Error() }); err != nil {
			t.Error(err)
		}
	}
	forget()
	t.Cleanup(forget) // after the gateways have ended, which give the list back
	clearRetention(t)
	return func() (gw, admin string, cmd *exec.Cmd) {
		addr := freeAddr(t)
		gw, cmd = startGateway(t, "-bundle", bundle, "-admin-addr", addr)
		return gw, "http://" + addr + "/v1/admin/", cmd
	}
}

// leavesOut asks for a stranger and beside an item, both to the end of the
// catalog: neither whole answer holds an item of out, and one of them holds
// each other.
func leavesOut(t *testing.T, gw string, out ...string) bool {
	t.Helper()
	_, best := post(t, gw+"/v1/recommend", map[string]any{"user_id": "nobody", "k": bundletest.Items})
	_, page := post(t, gw+"/v1/similar", map[string]any{"item_id": "item1", "k": bundletest.Items})
	for n := 2; n <= bundletest.Items; n++ {
		item := fmt.Sprint("item", n)
		if gone := slices.Contains(out, item); gone && best.has(item) || gone == page.has(item) {
			return false
		}
	}
	return len(best.Degraded) == 0 && len(page.Degraded) == 0
}

// admin posts body to an endpoint of the admin API and returns the status.
func admin(t *testing.T, url, body string) int {
	t.Helper()
	resp, err := http.Post(url, "application/json", strings.NewReader(body))
	if err != nil {
		t.Fatal(err)
	}
	defer resp.Body.Close() //nolint:errcheck // only the status is used
	return resp.StatusCode
}

// The items out of stock are named once, to one gateway: every gateway leaves
// them out, one started again from its first answer on, and so does the next
// bundle. While Valkey is paused the answers still do, and say that the list
// may have changed; a change is then refused (D112).
func TestOutOfStock(t *testing.T) {
	need(t)
	first, next := bundletest.Write(t), bundletest.Write(t, bundletest.Variant(t, 1))
	run := stockGateways(t, first)
	a, adminA, _ := run()
	b, adminB, process := run()
	leaves := func(gw string, out ...string) bool { return leavesOut(t, gw, out...) }
	call := func(url string, want int, body string) {
		t.Helper()
		if code := admin(t, url, body); code != want {
			t.Fatalf("%s %s: %d, want %d", url, body, code, want)
		}
	}
	if !leaves(a) || !leaves(b) {
		t.Fatal("without a list an answer lacks an item")
	}
	call(adminA+"out-of-stock", http.StatusOK, `{"items":["item3","item5"]}`)
	if !leaves(a, "item3", "item5") {
		t.Fatal("the gateway that took the list does not follow it")
	}
	eventually(t, 3*time.Second, "the other gateway does not follow the list", func() bool { return leaves(b, "item3", "item5") })
	call(adminB+"out-of-stock", http.StatusOK, `{"add":["item4"],"remove":["item5"]}`)
	eventually(t, 3*time.Second, "the first gateway does not follow the change", func() bool { return leaves(a, "item3", "item4") })
	terminate(t, process, 15*time.Second)
	if b, _, _ = run(); !leaves(b, "item3", "item4") {
		t.Fatal("a gateway started again does not follow the list")
	}
	call(adminA+"swap", http.StatusOK, fmt.Sprintf(`{"bundle":%q}`, next))
	if !leaves(a, "item3", "item4") {
		t.Fatal("the next bundle does not follow the list")
	}
	compose(t, "pause", "valkey")
	paused := true
	t.Cleanup(func() {
		if paused {
			compose(t, "unpause", "valkey")
		}
	})
	eventually(t, 15*time.Second, "no answer says that the list may have changed", func() bool {
		_, best := recommend(t, a, "nobody")
		_, page := post(t, a+"/v1/similar", map[string]any{"item_id": "item1", "k": bundletest.Items})
		if best.has("item3") || page.has("item3") {
			t.Fatalf("an item out of stock while Valkey is paused: %+v, %+v", best, page)
		}
		return slices.Contains(best.Degraded, "stock_unavailable") && slices.Contains(page.Degraded, "stock_unavailable")
	})
	call(adminA+"out-of-stock", http.StatusServiceUnavailable, `{"add":["item5"]}`)
	compose(t, "unpause", "valkey")
	paused = false
	eventually(t, 20*time.Second, "the answers do not recover", func() bool { return leaves(a, "item3", "item4") || leaves(a, "item3", "item4", "item5") })
}

// Valkey is killed right after one gateway has answered a change, and the
// other, which has not read it, makes the next one: both items stay out. With
// snapshots alone Valkey comes back without the first change, and the second,
// which is later, wins over the first gateway's list (D124).
func TestStockSurvivesAKill(t *testing.T) {
	need(t)
	run := stockGateways(t, bundletest.Write(t))
	a, adminA, _ := run()
	b, adminB, _ := run()
	t.Cleanup(func() { compose(t, "up", "-d", "--wait", "valkey") })
	for round := range 3 {
		if code := admin(t, adminA+"out-of-stock", `{"items":[]}`); code != http.StatusOK {
			t.Fatalf("round %d: the list is not cleared: %d", round, code)
		}
		eventually(t, 10*time.Second, "the other gateway does not follow the cleared list", func() bool { return leavesOut(t, b) })
		if code := admin(t, adminA+"out-of-stock", `{"add":["item3"]}`); code != http.StatusOK {
			t.Fatalf("round %d: the first change: %d", round, code)
		}
		composeKillValkey(t)
		compose(t, "up", "-d", "--wait", "valkey")
		eventually(t, 20*time.Second, "the other gateway takes no change", func() bool {
			return admin(t, adminB+"out-of-stock", `{"add":["item4"]}`) == http.StatusOK
		})
		for _, gw := range []string{a, b} {
			eventually(t, 10*time.Second, fmt.Sprintf("round %d: an answered change is lost", round), func() bool { return leavesOut(t, gw, "item3", "item4") })
		}
	}
}

// A volume on which the compose file of 0.3.0 ran holds a snapshot alone, and
// Valkey begins empty where it turns the append-only file on beside one.
// Compose's command takes the snapshot over, loses nothing in a kill, and
// leaves a snapshot after a clean stop, with which 0.3.0's goes on; what that
// writes is taken over again (D124).
func TestValkeyTakesOverAnOlderVolume(t *testing.T) {
	need(t)
	volume, port := id("e2e-valkey"), freeAddr(t)
	docker := func(args ...string) string {
		t.Helper()
		out, err := exec.Command("docker", args...).CombinedOutput()
		if err != nil {
			t.Fatalf("docker %s: %v\n%s", strings.Join(args, " "), err, out)
		}
		return strings.TrimSpace(string(out))
	}
	older := []string{"valkey-server", "--save", "60", "1", "--maxmemory", "1gb", "--maxmemory-policy", "volatile-ttl", "--maxmemory-samples", "10"}
	t.Cleanup(func() {
		exec.Command("docker", "rm", "-f", volume).Run()     //nolint:errcheck // nothing is left to use it
		exec.Command("docker", "volume", "rm", volume).Run() //nolint:errcheck // likewise
	})
	// Each server finds the keys of all before it and adds one of its own.
	for n, server := range []struct {
		command []string // nil for compose's
		end     string
	}{{older, "stop"}, {nil, "kill"}, {nil, "stop"}, {older, "stop"}, {nil, "kill"}, {nil, "kill"}} {
		compose(t, append([]string{"run", "-d", "--no-deps", "--name", volume, "-v", volume + ":/data", "-p", port + ":6379", "valkey"}, server.command...)...)
		eventually(t, 20*time.Second, "Valkey does not start", func() bool {
			out, _ := exec.Command("docker", "exec", volume, "valkey-cli", "ping").CombinedOutput() //nolint:errcheck // the output tells
			return strings.TrimSpace(string(out)) == "PONG"
		})
		if got := docker("exec", volume, "valkey-cli", "dbsize"); got != fmt.Sprint(n) {
			t.Fatalf("server %d finds %s keys, want %d", n, got, n)
		}
		docker("exec", volume, "valkey-cli", "set", fmt.Sprint("k", n), "v")
		docker(server.end, volume)
		docker("rm", volume)
	}
}

// Valkey was killed and is down when a shop goes back to the compose file of
// 0.3.0, whose server reads the snapshot alone. The commands of docs/RUNNING.md
// start it, wait until it has read what the kill left, which takes 2 s here,
// and stop it: the older server then has every key (D128).
func TestGoingBackAfterAKill(t *testing.T) {
	need(t)
	text, err := os.ReadFile("../../docs/RUNNING.md")
	if err != nil {
		t.Fatal(err)
	}
	// The stop is on the loop's line, so that Ctrl-C in the loop leaves it out: the snapshot is then the old one.
	block := regexp.MustCompile("```bash\n(docker compose up -d valkey\nuntil .+; done && docker compose stop\n)```").FindSubmatch(text)
	if block == nil {
		t.Fatal("docs/RUNNING.md has no commands to go back with")
	}
	try, sh := project(t, "services: {valkey: {ports: !override [], environment: {VALKEY_EXTRA_FLAGS: '--key-load-delay 500 --loading-process-events-interval-bytes 1024'}}}\n")
	sh("docker compose up -d --wait valkey")
	sh(`docker compose exec -T valkey valkey-cli eval "for i=1,4000 do server.call('set', 'k'..i, 1) end" 0`)
	sh(killValkey)
	sh(string(block[1]))
	older := sh("docker compose run -d --no-deps -e VALKEY_EXTRA_FLAGS= valkey valkey-server --save 60 1 2>/dev/null")
	var got string
	eventually(t, 10*time.Second, "the older server does not start", func() bool {
		var err error
		got, err = try("docker exec " + older + " valkey-cli -e dbsize")
		return err == nil
	})
	if got != "4000" {
		t.Errorf("0.3.0's Valkey finds %s keys of 4000", got)
	}
}

// With Kafka stopped, /v1/events answers 503 and /v1/recommend goes on as
// before.
func TestKafkaStopped(t *testing.T) {
	need(t)
	gw := gateway(t)
	ingest(t, id("e2e")) // creates the topic
	user := id("u")
	event := func(ts int64) map[string]any {
		return map[string]any{"events": []events.Event{{UserID: user, ItemID: "item3", TS: t0 + ts, Kind: "view"}}}
	}
	if code, resp := post(t, gw+"/v1/events", event(1)); code != http.StatusAccepted {
		t.Fatalf("/v1/events with Kafka up: %d %+v", code, resp)
	}
	compose(t, "stop", "kafka")
	t.Cleanup(func() { compose(t, "up", "-d", "--wait", "kafka") })
	if code, resp := post(t, gw+"/v1/events", event(2)); code != http.StatusServiceUnavailable {
		t.Fatalf("/v1/events with Kafka stopped: %d %+v", code, resp)
	}
	for range 20 {
		if code, resp := recommend(t, gw, user); code != http.StatusOK || len(resp.Degraded) != 0 || len(resp.Items) == 0 {
			t.Fatalf("/v1/recommend with Kafka stopped: %d %+v", code, resp)
		}
	}
}

// Valkey is killed and started again, and every user's history is as before
// (D124). Then the histories are deleted, as a loss of the host's disk writes
// would, and ingest's group is reset to a time before their events with
// kafka-consumer-groups, as docs/RUNNING.md tells: they are whole again
// (D080).
func TestValkeyKilledAndReplayed(t *testing.T) {
	need(t)
	const users = 4
	gw := gateway(t)
	group, prefix := id("e2e"), id("r")
	consumer := ingest(t, group)
	store := valkeyStore(t)
	ctx := context.Background()
	start := time.Now()
	var batch []events.Event
	want := make([][]string, users)
	for u := range users {
		for i := range int64(6) {
			e := events.Event{UserID: fmt.Sprint(prefix, "-", u), ItemID: fmt.Sprint("item", i+1), TS: t0 + i, Kind: "view"}
			batch, want[u] = append(batch, e), append(want[u], e.ItemID)
		}
	}
	if code, resp := post(t, gw+"/v1/events", map[string]any{"events": batch}); code != http.StatusAccepted {
		t.Fatalf("/v1/events: %d %+v", code, resp)
	}
	histories := func() ([][]string, error) {
		out := make([][]string, users)
		for u := range out {
			var err error
			if out[u], _, err = store.Before(ctx, fmt.Sprint(prefix, "-", u), history.MaxTS, 0); err != nil {
				return nil, err
			}
		}
		return out, nil
	}
	whole := func() bool {
		got, err := histories()
		return err == nil && slices.EqualFunc(got, want, slices.Equal)
	}
	eventually(t, 30*time.Second, "the events did not reach Valkey", whole)

	composeKillValkey(t)
	t.Cleanup(func() { compose(t, "up", "-d", "--wait", "valkey") })
	compose(t, "up", "-d", "--wait", "valkey")
	var got [][]string
	eventually(t, 20*time.Second, "Valkey does not answer after its start", func() bool {
		var err error
		got, err = histories()
		return err == nil
	})
	if !slices.EqualFunc(got, want, slices.Equal) {
		t.Fatalf("after the kill the histories are %v, not those before it, %v", got, want)
	}

	if err := infratest.ValkeyClient(t, infratest.ValkeyAddr(t)).Do(ctx, func(c valkey.Client) error {
		keys, err := c.Do(ctx, c.B().Keys().Pattern("*"+prefix+"-*").Build()).AsStrSlice()
		if err != nil {
			return err
		}
		if len(keys) != users {
			return fmt.Errorf("%d histories to delete, want %d", len(keys), users)
		}
		return c.Do(ctx, c.B().Del().Key(keys...).Build()).Error()
	}); err != nil {
		t.Fatal(err)
	}
	// The group can be reset only while it has no member.
	terminate(t, consumer, 10*time.Second)
	compose(t, "exec", "-T", "kafka", "/opt/kafka/bin/kafka-consumer-groups.sh", "--bootstrap-server", "localhost:9092",
		"--group", group, "--topic", events.Topic, "--reset-offsets", "--to-datetime", start.Add(-time.Second).UTC().Format("2006-01-02T15:04:05.000Z"), "--execute")
	ingest(t, group)
	eventually(t, 30*time.Second, "the replay does not bring the histories back", whole)
}

// writeSplit writes events as a split file, which -preload reads, in a new
// temporary directory.
func writeSplit(t *testing.T, evs []events.Event) string {
	t.Helper()
	var csv strings.Builder
	csv.WriteString("user_id,parent_asin,rating,timestamp\n")
	for _, e := range evs {
		fmt.Fprintf(&csv, "%s,%s,5.0,%d\n", e.UserID, e.ItemID, e.TS)
	}
	var b bytes.Buffer
	z := gzip.NewWriter(&b)
	_, err := z.Write([]byte(csv.String()))
	if err := errors.Join(err, z.Close()); err != nil {
		t.Fatal(err)
	}
	path := filepath.Join(t.TempDir(), "split.csv.gz")
	if err := os.WriteFile(path, b.Bytes(), 0o644); err != nil {
		t.Fatal(err)
	}
	return path
}

// streamBundle writes the test bundle with a stream window of an hour and
// items of the test's own, so that the other tests' events on the topic,
// which a gateway on it also reads, are left out of its state. It returns the
// directory and the names of the items, from 1, and of users.
func streamBundle(t *testing.T) (dir string, item, user func(n int) string) {
	t.Helper()
	prefix := id("s")
	item = func(n int) string { return fmt.Sprint(prefix, "-item", n) }
	user = func(n int) string { return fmt.Sprint(prefix, "-u", n) }
	return bundletest.Write(t, func(f map[string][]byte, m map[string]any) {
		var ids strings.Builder
		for i := 1; i <= bundletest.Items; i++ {
			fmt.Fprintln(&ids, item(i))
		}
		f["items.ids"] = []byte(ids.String())
		m["stream"] = map[string]any{"popular_window_ms": time.Hour.Milliseconds()}
	}), item, user
}

// A gateway that keeps the stream state, started again while Kafka is down,
// answers: what its -preload file and Valkey hold, with stream_incomplete.
// Once Kafka is back it reads the events it lacks, and the answers are whole
// (D103).
func TestGatewayStartsWithoutKafka(t *testing.T) {
	need(t)
	ingest(t, id("e2e"))
	dir, item, user := streamBundle(t)
	bought := func(i int, ts int64) (evs []events.Event) { // by so many customers that it is a best seller
		for n := range rec.Sellers {
			evs = append(evs, events.Event{UserID: user(n), ItemID: item(i), TS: ts, Kind: "view"})
		}
		return evs
	}
	args := []string{"-bundle", dir, "-preload", writeSplit(t, bought(1, t0+100))}
	gw, cmd := startGateway(t, args...)
	answer := func() response {
		code, resp := post(t, gw+"/v1/recommend", map[string]any{"user_id": id("new"), "k": 2, "ts": t0 + 1000})
		if code != http.StatusOK || !resp.has(item(1)) {
			t.Fatalf("%d %+v, want %s, which the -preload file holds", code, resp, item(1))
		}
		return resp
	}
	if code, resp := post(t, gw+"/v1/events", map[string]any{"events": bought(5, t0+200)}); code != http.StatusAccepted {
		t.Fatalf("/v1/events: %d %+v", code, resp)
	}
	eventually(t, 10*time.Second, "the events did not reach the state", func() bool { return answer().has(item(5)) })
	terminate(t, cmd, 20*time.Second)

	compose(t, "stop", "kafka")
	t.Cleanup(func() { compose(t, "up", "-d", "--wait", "kafka") })
	gw, _ = startGateway(t, args...)
	for range 20 {
		if resp := answer(); resp.has(item(5)) || !slices.Equal(resp.Degraded, []string{rec.StreamIncomplete}) {
			t.Fatalf("with Kafka stopped: %+v, want %s and no %s", resp, rec.StreamIncomplete, item(5))
		}
	}
	compose(t, "up", "-d", "--wait", "kafka")
	eventually(t, 30*time.Second, "the answers do not hold the event after Kafka is back", func() bool {
		resp := answer()
		if len(resp.Degraded) == 0 && !resp.has(item(5)) {
			t.Fatalf("an answer without a degradation lacks the event: %+v, want %s", resp, item(5))
		}
		return len(resp.Degraded) == 0
	})
}

// A gateway that keeps the stream state, restarted after events went
// through the topic, answers as the pipeline in process does over the same
// bundle, histories and state: its state holds the events produced before
// its start that its -preload file lacks (D062 point 3).
func TestGatewayRestartedKeepsStreamState(t *testing.T) {
	need(t)
	ingest(t, id("e2e"))
	dir, item, user := streamBundle(t)
	preload := []events.Event{{UserID: user(0), ItemID: item(1), TS: t0 + 100}, {UserID: user(0), ItemID: item(2), TS: t0 + 200}}
	for n := range rec.Crowd { // so that the histories are read
		for i := 5; i <= 7; i++ {
			preload = append(preload, events.Event{UserID: user(10 + n), ItemID: item(i), TS: t0 + int64(i)})
		}
	}
	sent := []events.Event{
		{UserID: user(1), ItemID: item(5), TS: t0 + 1000}, {UserID: user(1), ItemID: item(6), TS: t0 + 1010}, {UserID: user(1), ItemID: item(7), TS: t0 + 1020},
		{UserID: user(2), ItemID: item(6), TS: t0 + 1030}, {UserID: user(2), ItemID: item(7), TS: t0 + 1040}, {UserID: user(2), ItemID: item(8), TS: t0 + 1050},
		{UserID: user(3), ItemID: item(7), TS: t0 + 1060}, {UserID: user(3), ItemID: item(9), TS: t0 + 1070}, {UserID: user(0), ItemID: item(7), TS: t0 + 1080},
	}
	for i := range sent {
		sent[i].Kind = "view"
	}
	// No cache, and no stage budgets, as in process.
	args := []string{"-bundle", dir, "-preload", writeSplit(t, preload), "-cache-size", "0",
		"-budget-history", "0", "-budget-encoder", "0", "-budget-retrieval", "0", "-budget-shard", "0"}
	gw, cmd := startGateway(t, args...)
	if code, resp := post(t, gw+"/v1/events", map[string]any{"events": sent}); code != http.StatusAccepted {
		t.Fatalf("/v1/events: %d %+v", code, resp)
	}

	ctx := context.Background()
	all := append(slices.Clone(preload), sent...)
	want := history.NewMemory(0)
	rows := make([]dataset.Row, len(all))
	for i, e := range all {
		if err := want.Append(ctx, []history.Event{e.History()}); err != nil {
			t.Fatal(err)
		}
		rows[i] = dataset.Row{User: e.UserID, Item: e.ItemID, TS: e.TS}
	}
	store := valkeyStore(t)
	eventually(t, 30*time.Second, "the events did not reach Valkey", func() bool {
		for u := range 4 {
			w, _, err := want.Before(ctx, user(u), history.MaxTS, 0)
			if err != nil {
				t.Fatal(err)
			}
			got, _, err := store.Before(ctx, user(u), history.MaxTS, 0)
			if err != nil || !slices.Equal(got, w) {
				return false
			}
		}
		return true
	})
	terminate(t, cmd, 20*time.Second)
	gw, _ = startGateway(t, args...)

	b, err := bundle.Load(dir, bundle.Options{})
	if err != nil {
		t.Fatal(err)
	}
	defer b.Close() //nolint:errcheck // read only
	shards, err := shard.Build(b.Vectors, shard.DefaultConfig)
	if err != nil {
		t.Fatal(err)
	}
	slices.SortFunc(rows, func(a, b dataset.Row) int { return cmp.Compare(a.TS, b.TS) })
	evs, err := fresh.Events(ctx, want, b.Lookup, rows)
	if err != nil {
		t.Fatal(err)
	}
	p := rec.New(b, want, shards)
	p.Fresh = fresh.New(b.ItemCount)
	p.Fresh.Add(evs...)
	for _, u := range []string{user(0), user(1), user(2), user(3), id("new")} {
		for _, ts := range []int64{t0 + 1045, t0 + 5000} {
			req := rec.Request{User: u, K: bundletest.Items, TS: ts}
			w, err := p.Recommend(ctx, req)
			if err != nil {
				t.Fatal(err)
			}
			if u == user(1) && w.Coverage == nil {
				t.Fatalf("nothing is read of %s's history", u)
			}
			raw, err := json.Marshal(map[string]any{"user_id": u, "k": req.K, "ts": ts})
			if err != nil {
				t.Fatal(err)
			}
			resp, err := http.Post(gw+"/v1/recommend", "application/json", bytes.NewReader(raw))
			if err != nil {
				t.Fatal(err)
			}
			var got rec.Response
			err = json.NewDecoder(resp.Body).Decode(&got)
			if err := errors.Join(err, resp.Body.Close()); err != nil || resp.StatusCode != http.StatusOK {
				t.Fatalf("/v1/recommend: %d %v", resp.StatusCode, err)
			}
			if len(got.Degraded) > 0 || !slices.Equal(got.Items, w.Items) {
				t.Fatalf("user %s at %d after the restart: degraded %v, items %v; in process %v", u, ts, got.Degraded, got.Items, w.Items)
			}
		}
	}
}

// A -history-retention left in Valkey by an interrupted run, or by an
// ingest run by hand with another value, does not stop the gateway of a
// test that starts it before its ingest.
func TestGatewayAfterARetentionLeftInValkey(t *testing.T) {
	need(t)
	client := infratest.ValkeyClient(t, infratest.ValkeyAddr(t))
	ctx := context.Background()
	if err := client.Do(ctx, func(c valkey.Client) error {
		return c.Do(ctx, c.B().Set().Key("history-retention").Value("3600000").Build()).Error()
	}); err != nil {
		t.Fatal(err)
	}
	gateway(t)
}

// Ingest starts on a full Valkey, where it cannot record its
// -history-retention: it logs a warning and goes on, and retries the
// events until Valkey has room (D035, D082).
func TestIngestStartsOnAFullValkey(t *testing.T) {
	need(t)
	client := infratest.ValkeyClient(t, infratest.ValkeyAddr(t))
	ctx := context.Background()
	var maxmemory string
	if err := client.Do(ctx, func(c valkey.Client) error {
		m, err := c.Do(ctx, c.B().ConfigGet().Parameter("maxmemory").Build()).AsStrMap()
		maxmemory = m["maxmemory"]
		return err
	}); err != nil {
		t.Fatal(err)
	}
	config := func(v string) error {
		return client.Do(ctx, func(c valkey.Client) error {
			return c.Do(ctx, c.B().ConfigSet().ParameterValue().ParameterValue("maxmemory", v).Build()).Error()
		})
	}
	t.Cleanup(func() {
		if err := config(maxmemory); err != nil {
			t.Error(err)
		}
	})
	if err := config("1"); err != nil {
		t.Fatal(err)
	}
	ingest(t, id("e2e"), "-history-retention", "1h")
}

// A gateway with Kafka whose -history-retention differs from the one ingest
// recorded in Valkey exits at start, naming both; one with the same value
// starts (D082).
func TestGatewayRefusesAnotherRetention(t *testing.T) {
	need(t)
	t.Cleanup(func() { clearRetention(t) }) // the other tests' processes keep every event
	ingest(t, id("e2e"), "-history-retention", "1h")
	cmd := start(t, "gateway", "-addr", freeAddr(t), "-admin-addr", "", "-bundle", bundletest.Write(t),
		"-valkey-addr", infratest.ValkeyAddr(t), "-kafka-brokers", strings.Join(infratest.KafkaBrokers(t), ","))
	exited := make(chan error, 1)
	go func() { exited <- cmd.Wait() }()
	select {
	case err := <-exited:
		const want = "-history-retention differs from ingest's: 0s here, 1h0m0s recorded by ingest in Valkey"
		if out := cmd.Stdout.(*bytes.Buffer).String(); err == nil || !strings.Contains(out, want) {
			t.Fatalf("gateway exited with %v, output %q; want an error and %q", err, out, want)
		}
	case <-time.After(20 * time.Second):
		t.Fatal("a gateway without ingest's -history-retention still runs 20 s after its start")
	}
	startGateway(t, "-bundle", bundletest.Write(t), "-history-retention", "1h")
}
