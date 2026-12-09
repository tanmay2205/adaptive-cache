package policy

import (
	"fmt"
	"strings"
	"testing"
)

func seq(from, to int) string {
	var b []string
	for i := from; i <= to; i++ {
		b = append(b, fmt.Sprint(i))
	}
	return strings.Join(b, " ")
}

// Same traces and answers as sim/tests/test_modern.py.
func TestS3FIFOOneHitWondersGoToGhostThenMain(t *testing.T) {
	check(t, NewS3FIFO(10), seq(1, 11)+" 1 2", 10,
		strings.Repeat("m", 13), []string{"1", "2", "3"})
}

func TestS3FIFOTwoHitsPromoteOneHitDoesNot(t *testing.T) {
	fill := seq(2, 10) + " 11"
	check(t, NewS3FIFO(10), "1 1 1 "+fill+" 1", 10,
		"mHH"+strings.Repeat("m", 10)+"H", []string{"2"})
	check(t, NewS3FIFO(10), "1 1 "+fill, 10,
		"mH"+strings.Repeat("m", 10), []string{"1"})
}

func TestS3FIFOShares(t *testing.T) {
	for _, c := range []struct{ cap, s, m, g int64 }{
		{10, 1, 9, 9}, {1, 0, 1, 0}, {30, 3, 27, 27}, {7, 0, 7, 6},
	} {
		p := NewS3FIFO(c.cap)
		if p.sCap != c.s || p.mCap != c.m || p.gCap != c.g {
			t.Errorf("cap %d: S %d M %d G %d", c.cap, p.sCap, p.mCap, p.gCap)
		}
	}
}

func TestS3FIFOCapacityOneAndEmpty(t *testing.T) {
	// S share 0: every key still enters S and is evicted from there.
	check(t, NewS3FIFO(1), "A B A", 1, "mmm", []string{"A", "B"})
	p := NewS3FIFO(5)
	if _, ok := p.Victim(); ok {
		t.Error("victim from empty S3-FIFO")
	}
	p.OnHit("x", zero)
	p.OnDelete("x")
}

func TestRegistry(t *testing.T) {
	for _, n := range Names() {
		p, err := New(n, 10)
		if err != nil || p.Name() != n {
			t.Errorf("New(%q) = %v, %v", n, p, err)
		}
	}
	if _, err := New("ARC", 10); err == nil {
		t.Error("unknown name accepted")
	}
	if fmt.Sprint(Names()) != "[FIFO LFU LRU S3-FIFO SIEVE]" {
		t.Errorf("names %v", Names())
	}
}
