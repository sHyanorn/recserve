package e2e

import (
	"fmt"
	"os"
	"regexp"
	"strings"
	"testing"
	"time"
)

// A power cut leaves zeros at the end of Valkey's append-only file, with whole
// records behind them if the disk wrote those first, and Valkey does not start
// on such a file. Compose's command cuts it off there, keeps the piece and says
// so, for each file that the manifest names. Zeros further from the end than a cut leaves them are damage of another
// kind: it changes nothing and names docs/RUNNING.md, whose commands bring back
// what came before them (D180).
func TestValkeyStartsAfterAPowerCut(t *testing.T) {
	need(t)
	text, err := os.ReadFile("../../docs/RUNNING.md")
	if err != nil {
		t.Fatal(err)
	}
	byHand := regexp.MustCompile("(?s)## When Valkey does not start\n.*?```bash\n(.*?)```").FindSubmatch(text)
	if byHand == nil {
		t.Fatal("docs/RUNNING.md has no commands for a Valkey that does not start")
	}
	try, sh := project(t, `services: {kafka: {ports: !override []}, valkey: {ports: !override [], restart: "no"}}`)
	const file = "appendonlydir/appendonly.aof.1.incr.aof"
	inVolume := func(command string) string {
		t.Helper()
		return sh("docker compose run --rm --no-deps -T valkey sh -c '" + command + "' 2>/dev/null")
	}
	size := func() string { t.Helper(); return inVolume("stat -c %s " + file) }
	dbsize := func() string {
		t.Helper()
		return sh("docker compose exec -T valkey valkey-cli dbsize")
	}
	sh("docker compose up -d --wait valkey")
	keys := 0
	for _, tail := range []struct{ name, command string }{
		{"zeros", "head -c 3000 /dev/zero >> " + file},
		{"zeros and records", "tail -c 1000 " + file + " > r && (head -c 3000 /dev/zero && cat r) >> " + file + " && rm r"},
		{"half a record", "printf \"*3\\r\\n\\$3\\r\\nSE\" >> " + file},
	} {
		keys += 100
		sh(fmt.Sprintf(`docker compose exec -T valkey valkey-cli eval "for i=1,%d do server.call('set', 'k'..i, 1) end" 0`, keys))
		sh("docker compose kill valkey")
		before := size()
		inVolume(tail.command)
		sh("docker compose up -d --wait valkey")
		if got := dbsize(); got != fmt.Sprint(keys) {
			t.Fatalf("%s: Valkey finds %s keys of %d", tail.name, got, keys)
		}
		if log := sh("docker compose logs valkey"); !strings.Contains(log, "of "+file+" cannot be read, as after a power cut. They are now in appendonly.cut-") {
			t.Fatalf("%s: the log does not say what was cut from byte %s on:\n%s", tail.name, before, log)
		}
		time.Sleep(time.Second) // a piece is named by the second
	}
	if got := inVolume("ls appendonly.cut-* | wc -l"); got != "3" {
		t.Fatalf("%s pieces are kept, want 3", got)
	}

	// 65 MiB behind the zeros.
	sh("docker compose kill valkey")
	inVolume("(head -c 3000 /dev/zero && head -c 68157440 /dev/urandom) >> " + file)
	before := size()
	if out, err := try("docker compose up -d --wait valkey"); err == nil {
		t.Fatalf("Valkey starts on a file with damage in its middle:\n%s", out)
	}
	if log := sh("docker compose logs valkey"); !strings.Contains(log, "nothing was changed: see docs/RUNNING.md, When Valkey does not start") || size() != before {
		t.Fatalf("the file has %s bytes and had %s, and the log says\n%s", size(), before, log)
	}
	sh(string(byHand[1]))
	eventually(t, 20*time.Second, "Valkey does not start after the commands of docs/RUNNING.md", func() bool {
		_, err := try("docker compose exec -T valkey valkey-cli -e dbsize")
		return err == nil
	})
	if got := dbsize(); got != fmt.Sprint(keys) {
		t.Errorf("after the commands of docs/RUNNING.md Valkey finds %s keys of %d", got, keys)
	}

	// Valkey had begun a second file for a rewrite, and both end in zeros.
	sh("docker compose kill valkey")
	inVolume("cd appendonlydir && printf \"*3\\r\\n\\$3\\r\\nSET\\r\\n\\$4\\r\\nlast\\r\\n\\$1\\r\\n1\\r\\n\" > appendonly.aof.2.incr.aof && " +
		"echo \"file appendonly.aof.2.incr.aof seq 2 type i\" >> appendonly.aof.manifest && head -c 2000 /dev/zero | tee -a appendonly.aof.1.incr.aof >> appendonly.aof.2.incr.aof")
	sh("docker compose up -d --wait valkey")
	if got := dbsize(); got != fmt.Sprint(keys+1) {
		t.Errorf("with two damaged files Valkey finds %s keys of %d", got, keys+1)
	}
	if got := inVolume("ls appendonly.cut-* | wc -l"); got != "5" {
		t.Errorf("%s pieces are kept, want 5", got)
	}
}
