package main

import (
	"os"
	"regexp"
	"strconv"
	"testing"
	"time"
)

// README.md and tools/bundle/README.md give -history-retention as a
// duration and the bundle's RETENTION, or build.py's --retention, in days:
// each value of either is the same span, as a gateway refuses a bundle
// built for another (D081, amended).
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
	}
}

// README.md and docs/RUNNING.md name the images, and docs/openapi.yaml the API,
// by the version of CHANGELOG.md's newest section with one, the last that was or the next that
// will be released.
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
	for _, path := range []string{"../../README.md", "../../docs/RUNNING.md"} {
		text, err := os.ReadFile(path)
		if err != nil {
			t.Fatal(err)
		}
		images := regexp.MustCompile(`ghcr\.io/shyanorn/recserve-[a-z]+:([^ `+"`"+`]+)`).FindAllSubmatch(text, -1)
		if len(images) == 0 {
			t.Errorf("%s names no image with a version", path)
		}
		for _, m := range images {
			if string(m[1]) != string(newest[1]) {
				t.Errorf("%s names %s, and CHANGELOG.md's newest version is %s", path, m[0], newest[1])
			}
		}
	}
}
