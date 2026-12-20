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
