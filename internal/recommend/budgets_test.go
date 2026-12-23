package recommend

import (
	"os"
	"regexp"
	"testing"
	"time"
)

// The default budgets are those of docs/SPEC.md §5.
func TestDefaultBudgetsAreTheSpecs(t *testing.T) {
	spec, err := os.ReadFile("../../docs/SPEC.md")
	if err != nil {
		t.Fatal(err)
	}
	for stage, want := range map[string]time.Duration{
		"Feature lookup": DefaultBudgets.History, "User encoder": DefaultBudgets.Encoder,
		"Retrieval": DefaultBudgets.Retrieval, "Ranking": DefaultBudgets.Ranker,
	} {
		m := regexp.MustCompile(`(?m)^\| ` + stage + `[^|]*\| ([0-9]+) ms`).FindSubmatch(spec)
		if m == nil {
			t.Fatalf("docs/SPEC.md gives no budget for %s", stage)
		}
		if string(m[1])+"ms" != want.String() {
			t.Errorf("%s: docs/SPEC.md gives %s ms, the default is %v", stage, m[1], want)
		}
	}
}
