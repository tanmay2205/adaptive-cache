package policy

import (
	"strings"
	"testing"
	"time"
)

// replay runs keys through a policy with an item-count capacity, the way the
// Python runner does (warm-up 0), and returns the hit/miss string ("H"/"m")
// and the evicted keys. It mirrors sim/tests/test_classic.py so both tracks
// are checked against the same hand-worked answers. A token "-X" is a
// DELETE of X: it removes X if cached and is not counted, like the runner.
func replay(t *testing.T, p Policy, keys string, capacity int) (string, []string) {
	t.Helper()
	cached := map[string]bool{}
	var hits strings.Builder
	var evicted []string
	now := time.Unix(0, 0)
	for _, k := range strings.Fields(keys) {
		if strings.HasPrefix(k, "-") { // "-X" = DELETE X, not counted
			if k = k[1:]; cached[k] {
				delete(cached, k)
				p.OnDelete(k)
			}
			continue
		}
		if cached[k] {
			p.OnHit(k, now)
			hits.WriteString("H")
			continue
		}
		for len(cached) >= capacity {
			v, ok := p.Victim()
			if !ok {
				t.Fatalf("no victim with %d cached keys", len(cached))
			}
			delete(cached, v)
			p.OnEvict(v)
			evicted = append(evicted, v)
		}
		cached[k] = true
		p.OnInsert(k, 1, 0, now)
		hits.WriteString("m")
	}
	return hits.String(), evicted
}

func check(t *testing.T, p Policy, keys string, capacity int, wantHits string, wantEv []string) {
	t.Helper()
	hits, ev := replay(t, p, keys, capacity)
	if hits != wantHits || strings.Join(ev, ",") != strings.Join(wantEv, ",") {
		t.Errorf("%s on %q cap %d: got %s %v, want %s %v",
			p.Name(), keys, capacity, hits, ev, wantHits, wantEv)
	}
}

func TestLRUHandTrace(t *testing.T) {
	// A m, B m, A H (A most recent), C m evicts B, A H
	check(t, NewLRU(), "A B A C A", 2, "mmHmH", []string{"B"})
}

func TestFIFOHandTrace(t *testing.T) {
	// FIFO evicts A at C despite the hit on A, so the last A misses
	check(t, NewFIFO(), "A B A C A", 2, "mmHmm", []string{"A", "B"})
}

func TestLRULongerTrace(t *testing.T) {
	// cap 3: A B C, A H (order B C A), D evicts B, C H (order A D C),
	// E evicts A, A misses and evicts D
	check(t, NewLRU(), "A B C A D C E A", 3, "mmmHmHmm", []string{"B", "A", "D"})
}

func TestDeleteRemovesFromOrder(t *testing.T) {
	for _, p := range []Policy{NewFIFO(), NewLRU()} {
		p.OnInsert("A", 1, 0, time.Time{})
		p.OnInsert("B", 1, 0, time.Time{})
		p.OnDelete("A")
		if v, ok := p.Victim(); !ok || v != "B" {
			t.Errorf("%s: victim after deleting A = %q %v, want B", p.Name(), v, ok)
		}
		p.OnDelete("B")
		if _, ok := p.Victim(); ok {
			t.Errorf("%s: empty policy returned a victim", p.Name())
		}
	}
}

func TestReinsertAfterEvictGoesToBack(t *testing.T) {
	p := NewFIFO()
	for _, k := range []string{"A", "B"} {
		p.OnInsert(k, 1, 0, time.Time{})
	}
	p.OnEvict("A")
	p.OnInsert("A", 1, 0, time.Time{})
	if v, _ := p.Victim(); v != "B" {
		t.Errorf("victim = %q, want B", v)
	}
}

func TestUnknownKeysAreIgnored(t *testing.T) {
	for _, p := range []Policy{NewFIFO(), NewLRU()} {
		p.OnHit("nope", time.Time{})
		p.OnEvict("nope")
		p.OnDelete("nope")
		if _, ok := p.Victim(); ok {
			t.Errorf("%s: victim from empty policy", p.Name())
		}
	}
}

// Both types satisfy the interface (checked at compile time).
var _ Policy = (*FIFO)(nil)
var _ Policy = (*LRU)(nil)
