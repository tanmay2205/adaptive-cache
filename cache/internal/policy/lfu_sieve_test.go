package policy

import (
	"testing"
	"time"
)

var zero time.Time

// Same traces and answers as sim/tests/test_classic.py (LFU) and
// sim/tests/test_modern.py (SIEVE).

func TestLFUFrequencyWins(t *testing.T) {
	check(t, NewLFU(), "A A B C B", 2, "mHmmm", []string{"B", "C"})
}

func TestLFUTieGoesToLeastRecentlyUsed(t *testing.T) {
	check(t, NewLFU(), "A B A B C", 2, "mmHHm", []string{"A"})
}

func TestLFUTieAfterHitsUsesRecencyNotInsertion(t *testing.T) {
	check(t, NewLFU(), "A A B B A C", 2, "mHmHHm", []string{"B"})
}

func TestLFUDeleteThenVictim(t *testing.T) {
	check(t, NewLFU(), "A A B -B C D", 2, "mHmmm", []string{"C"})
}

func TestLFUCountGapsAndEmptyNodes(t *testing.T) {
	// A count 3, B count 1, C count 1: D evicts B (count 1, older than C);
	// then deleting C leaves A(3) and D(1): E evicts D.
	check(t, NewLFU(), "A A A B C D -C E F", 3, "mHHmmmmm", []string{"B", "D"})
}

func TestSIEVENewKeyIsFirstVictim(t *testing.T) {
	check(t, NewSIEVE(), "A B C D", 3, "mmmm", []string{"A"})
}

func TestSIEVEVisitedKeySurvivesInPlace(t *testing.T) {
	check(t, NewSIEVE(), "A B C A D D E F", 3, "mmmHmHmm", []string{"B", "C", "E"})
}

func TestSIEVEHandWrapsToTail(t *testing.T) {
	check(t, NewSIEVE(), "A B C A B D E F", 3, "mmmHHmmm", []string{"C", "A", "B"})
}

func TestSIEVEAllVisitedFullLap(t *testing.T) {
	check(t, NewSIEVE(), "A B C A B C D", 3, "mmmHHHm", []string{"A"})
}

func TestSIEVEDeleteOfHandKeyPassesHandOn(t *testing.T) {
	check(t, NewSIEVE(), "A B C A D -C E F", 3, "mmmHmmm", []string{"B", "D"})
}

func TestNewPoliciesEmptyAndUnknownKeys(t *testing.T) {
	for _, p := range []Policy{NewLFU(), NewSIEVE()} {
		if _, ok := p.Victim(); ok {
			t.Errorf("%s: victim from empty policy", p.Name())
		}
		p.OnHit("x", zero)
		p.OnEvict("x")
		p.OnDelete("x")
		if _, ok := p.Victim(); ok {
			t.Errorf("%s: unknown keys created state", p.Name())
		}
	}
}
