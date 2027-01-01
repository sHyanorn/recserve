package main

import (
	"bytes"
	"errors"
	"fmt"
	"math"
	"os"
	"os/exec"
	"path/filepath"
	"regexp"
	"slices"
	"strconv"
	"strings"
	"testing"
	"time"
)

// README.md and tools/bundle/README.md give -history-retention as a
// duration and the bundle's RETENTION, or build.py's --retention, in days:
// each value of either is the same span, as a gateway refuses a bundle
// built for another (D081, amended). deploy/compose.yaml's is README.md's, and
// its Kafka keeps two of them (D108).
func TestReadmeRetention(t *testing.T) {
	flag := regexp.MustCompile(`-history-retention[ =]([0-9]+h)`)
	days := regexp.MustCompile(`(?:RETENTION=|--retention )([0-9]+)`)
	for _, path := range []string{"../../README.md", "../../tools/bundle/README.md"} {
		text, err := os.ReadFile(path)
		if err != nil {
			t.Fatal(err)
		}
		var spans []time.Duration
		var given []string
		flags, bundles := flag.FindAllSubmatch(text, -1), days.FindAllSubmatch(text, -1)
		for _, m := range flags {
			d, err := time.ParseDuration(string(m[1]))
			if err != nil {
				t.Fatal(err)
			}
			spans, given = append(spans, d), append(given, string(m[0]))
		}
		for _, m := range bundles {
			n, err := strconv.Atoi(string(m[1]))
			if err != nil {
				t.Fatal(err)
			}
			spans, given = append(spans, time.Duration(n)*24*time.Hour), append(given, string(m[0]))
		}
		if len(flags) == 0 || len(bundles) == 0 {
			t.Fatalf("%s gives %q, want -history-retention and RETENTION", path, given)
		}
		for _, d := range spans {
			if d != spans[0] {
				t.Fatalf("%s gives %q, the spans %v, want one span", path, given, spans)
			}
		}
		if path != "../../README.md" {
			continue
		}
		compose, err := os.ReadFile("../../deploy/compose.yaml")
		if err != nil {
			t.Fatal(err)
		}
		hours := int(spans[0].Hours())
		for _, want := range []string{fmt.Sprintf("{RETENTION:-%dh}", hours), fmt.Sprintf("{KAFKA_RETENTION_HOURS:-%d}", 2*hours)} {
			if !strings.Contains(string(compose), want) {
				t.Errorf("deploy/compose.yaml does not give %s, README.md's span", want)
			}
		}
	}
}

// README.md and docs/RUNNING.md name the images, and docs/openapi.yaml the API,
// by the version of CHANGELOG.md's newest section with one, the last that was or the next that
// will be released, and so do deploy/compose.yaml and deploy/weekly.sh the images they run. The
// files that a document has a shop download come from that version's tag.
func TestReadmeImages(t *testing.T) {
	log, err := os.ReadFile("../../CHANGELOG.md")
	if err != nil {
		t.Fatal(err)
	}
	newest := regexp.MustCompile(`(?m)^## \[([0-9.]+)\]`).FindSubmatch(log)
	if newest == nil {
		t.Fatal("CHANGELOG.md has no section with a version")
	}
	api, err := os.ReadFile("../../docs/openapi.yaml")
	if err != nil {
		t.Fatal(err)
	}
	if v := regexp.MustCompile(`(?m)^  version: (.+)$`).FindSubmatch(api); v == nil || string(v[1]) != string(newest[1]) {
		t.Errorf("docs/openapi.yaml gives %q, and CHANGELOG.md's newest version is %s", v, newest[1])
	}
	compose, err := os.ReadFile("../../deploy/compose.yaml")
	if err != nil {
		t.Fatal(err)
	}
	tags := regexp.MustCompile(`recserve-\}[a-z]+:\$\{TAG:-([0-9.]+)\}`).FindAllSubmatch(compose, -1)
	if len(tags) != 4 {
		t.Errorf("deploy/compose.yaml names %d images with a version, want 4", len(tags))
	}
	for _, m := range tags {
		if string(m[1]) != string(newest[1]) {
			t.Errorf("deploy/compose.yaml names %s, and CHANGELOG.md's newest version is %s", m[0], newest[1])
		}
	}
	plugin, err := os.ReadFile("../../deploy/recserve-shelf.php")
	if err != nil {
		t.Fatal(err)
	}
	if want := "\n * Version: " + string(newest[1]) + "\n"; !strings.Contains(string(plugin), want) {
		t.Errorf("deploy/recserve-shelf.php does not give%s as its version, CHANGELOG.md's newest", strings.TrimPrefix(strings.TrimSpace(want), "* Version:"))
	}
	weekly, err := os.ReadFile("../../deploy/weekly.sh")
	if err != nil {
		t.Fatal(err)
	}
	if want := "tag=${tag:-" + string(newest[1]) + "}"; !strings.Contains(string(weekly), want) {
		t.Errorf("deploy/weekly.sh does not give %s, CHANGELOG.md's newest version", want)
	}
	docs, err := filepath.Glob("../../docs/*.md")
	if err != nil {
		t.Fatal(err)
	}
	// A file for a shop comes from the tag of the images it is used with: main moves on before a release.
	// Every way from one version to the next goes to the last version that one of them names, since the older ones show what single customers bought, and a
	// way back names its own.
	move := regexp.MustCompile(`(?m)^(?:## )?From [0-9.]+ to ([0-9.]+)$`)
	back := regexp.MustCompile(`^Back to ([0-9.]+)\n`)
	links := 0
	for _, path := range append(docs, "../../README.md", "../../tools/bundle/README.md") {
		text, err := os.ReadFile(path)
		if err != nil {
			t.Fatal(err)
		}
		moves := move.FindAllSubmatch(text, -1)
		for _, section := range bytes.Split(text, []byte("\n## ")) {
			title, _, _ := bytes.Cut(section, []byte("\n"))
			for _, part := range bytes.Split(section, []byte("\n### ")) {
				want := string(newest[1])
				if move.Match(title) {
					want = string(moves[len(moves)-1][1])
					if b := back.FindSubmatch(part); b != nil {
						want = string(b[1])
					}
				}
				for _, m := range regexp.MustCompile(`raw\.githubusercontent\.com/sHyanorn/recserve/([^/ ]+)/[^\s)`+"`"+`]*`).FindAllSubmatch(part, -1) {
					links++
					if string(m[1]) != "v"+want {
						t.Errorf("%s links to %s, want v%s", path, m[0], want)
					}
				}
			}
		}
	}
	if links == 0 {
		t.Error("no document links to a file of a version")
	}
	for _, path := range []string{"../../README.md", "../../docs/RUNNING.md", "../../docs/SHOPS.md", "../../tools/bundle/README.md"} {
		text, err := os.ReadFile(path)
		if err != nil {
			t.Fatal(err)
		}
		images := regexp.MustCompile(`ghcr\.io/shyanorn/recserve-[a-z]+:([^$ `+"`"+`]+)`).FindAllSubmatch(text, -1)
		if len(images) == 0 {
			t.Errorf("%s names no image with a version", path)
		}
		for _, m := range images {
			if string(m[1]) != string(newest[1]) {
				t.Errorf("%s names %s, want %s", path, m[0], newest[1])
			}
		}
	}
}

// What docs/RUNNING.md and docs/SHELF-SHOPIFY.md say that a shop loses without
// its purchases is what bench-results/between/lose.md and days.md have, shop by
// shop (D465).
func TestDocsWithoutPurchases(t *testing.T) {
	read := func(path string) string {
		text, err := os.ReadFile("../../" + path)
		if err != nil {
			t.Fatal(err)
		}
		return string(text)
	}
	// The cells of a column of a record's tables, by heading, shop and day.
	cells := func(path, column string) map[string]map[string]map[int]string {
		out, heading, shop, at := map[string]map[string]map[int]string{}, "", "", -1
		for _, line := range strings.Split(read(path), "\n") {
			row := strings.Split(line, " | ")
			if name, ok := strings.CutPrefix(line, "## "); ok {
				heading, out[name] = name, map[string]map[int]string{}
			} else if name, ok := strings.CutPrefix(line, "### "); ok && heading != "" {
				shop, at, out[heading][name] = name, -1, map[int]string{}
			} else if strings.HasPrefix(line, "| days since the export |") {
				at = slices.Index(row, column)
			} else if day, err := strconv.Atoi(strings.TrimPrefix(row[0], "| ")); err == nil && at > 0 {
				out[heading][shop][day] = row[at]
			}
		}
		return out
	}
	const fresh, all = "New ones, without `own`", "All, with `\"own\":\"auto\"`"
	names := map[string]string{"uci": "the wholesaler", "electronics": "the electronics shop", "uci, 2,000 orders": "the small wholesalers"}
	lost := cells("bench-results/between/lose.md", "loss")
	// The least and the most that is lost so many days after the export, and where.
	ends := func(heading string, day int) (least, most int, where [2]string) {
		least = 100
		for shop, days := range lost[heading] {
			loss, err := strconv.ParseFloat(strings.TrimPrefix(strings.Split(days[day], "%")[0], "-"), 64)
			if err != nil {
				t.Fatalf("%s, %s, day %d: %v", heading, shop, day, err)
			}
			if n := int(math.Round(loss)); n < least {
				least, where[0] = n, names[shop]
			}
			if n := int(math.Round(loss)); n > most {
				most, where[1] = n, names[shop]
			}
		}
		return least, most, where
	}
	least7, most7, at7 := ends(fresh, 7)
	least14, most14, at14 := ends(fresh, 14)
	own7, ownMost7, _ := ends(all, 7)
	own14, ownMost14, _ := ends(all, 14)

	ahead := cells("bench-results/between/days.md", "nothing sent less the best sellers")
	// The first day from which on, to the 14th, the best sellers of the day find more.
	behind := map[string]int{}
	for heading, shops := range ahead {
		for shop, days := range shops {
			if len(days) != 15 {
				t.Fatalf("%s, %s: %d days, want 15", heading, shop, len(days))
			}
			day := 15
			for day > 0 && strings.HasPrefix(days[day-1], "-") {
				day--
			}
			if heading == fresh {
				behind[shop] = day
			} else if day < 15 {
				t.Errorf("with own auto the best sellers find more at %s, and docs/RUNNING.md says nowhere", shop)
			}
		}
	}
	if len(behind) != 7 || behind["cosmetics"] != behind["Ta-Feng"] || behind["uci"] != 15 || behind["uci, 2,000 orders"] != 15 || behind["cosmetics, 2,000 orders"] != 0 {
		t.Errorf("the best sellers find more from these days on: %v", behind)
	}

	running := read("docs/RUNNING.md")
	for _, want := range []string{
		fmt.Sprintf("%d%% less at %s to %d%% less at %s a week after the export, and %d%% less at %s to %d%% less at %s two weeks after", least7, at7[0], most7, at7[1], least14, at14[0], most14, at14[1]),
		fmt.Sprintf("from the %drd day after the export on at the cosmetics shop and the grocery, from the %dth at the electronics shop and from the %dth at the small ones", behind["cosmetics"], behind["electronics"], behind["electronics, 2,000 orders"]),
		fmt.Sprintf("%d%% to %d%% after a week and %d%% to %d%% after two", own7, ownMost7, own14, ownMost14),
	} {
		if !strings.Contains(running, want) {
			t.Errorf("docs/RUNNING.md does not say %q", want)
		}
	}
	if want := fmt.Sprintf("%d%% to %d%% less", least14, most14); !strings.Contains(read("docs/SHELF-SHOPIFY.md"), want) {
		t.Errorf("docs/SHELF-SHOPIFY.md does not say %q", want)
	}
}

// The commands that docs/RUNNING.md gives for the move from the compose file
// of 0.2.0, on a docker whose second copy fails: they delete the two volumes
// they were filling and leave every other one of the project (D111).
func TestAFailedMoveDeletesItsTwoVolumes(t *testing.T) {
	text, err := os.ReadFile("../../docs/RUNNING.md")
	if err != nil {
		t.Fatal(err)
	}
	block := regexp.MustCompile("(?s)```bash\n(if docker volume inspect recserve_kafka.*?)```").FindSubmatch(text)
	if block == nil {
		t.Fatal("docs/RUNNING.md has no block that fills the new volumes")
	}
	for _, c := range []struct {
		fails string
		want  []string // the calls after the copies
	}{
		{"kafka-logs", []string{"compose rm -sf kafka valkey", "volume rm recserve_kafka recserve_valkey"}},
		{"nothing", []string{"compose up -d"}},
	} {
		dir := t.TempDir()
		docker := fmt.Sprintf("#!/bin/sh\necho \"$*\" >> calls\ncase \"$*\" in \"volume inspect\"* | *%s*) exit 1 ;; esac\n", c.fails)
		if err := errors.Join(os.WriteFile(filepath.Join(dir, "docker"), []byte(docker), 0o755), //nolint:gosec // a command
			os.WriteFile(filepath.Join(dir, "dump.rdb"), nil, 0o600), os.Mkdir(filepath.Join(dir, "kafka-logs"), 0o700)); err != nil {
			t.Fatal(err)
		}
		cmd := exec.Command("bash", "-c", string(block[1]))
		cmd.Dir, cmd.Env = dir, append(os.Environ(), "PATH="+dir+":"+os.Getenv("PATH"))
		if out, err := cmd.CombinedOutput(); err != nil {
			t.Fatalf("%v\n%s", err, out)
		}
		calls, err := os.ReadFile(filepath.Join(dir, "calls"))
		if err != nil {
			t.Fatal(err)
		}
		got := strings.Split(strings.TrimSpace(string(calls)), "\n")
		if last := slices.IndexFunc(got, func(s string) bool { return strings.Contains(s, "kafka-logs") }); last < 0 || !slices.Equal(got[last+1:], c.want) {
			t.Errorf("with %s failing the commands are %q, want them to end in %q", c.fails, got, c.want)
		}
	}
}
