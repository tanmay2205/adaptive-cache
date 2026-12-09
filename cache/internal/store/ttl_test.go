package store

import (
	"errors"
	"fmt"
	"math/rand/v2"
	"sync"
	"testing"
	"time"

	"github.com/tanmay2205/adaptive-cache/cache/internal/policy"
)

// fakeClock is a clock tests move by hand. It has a lock because the sweeper
// goroutine may read it.
type fakeClock struct {
	mu sync.Mutex
	t  time.Time
}

func (c *fakeClock) Now() time.Time {
	c.mu.Lock()
	defer c.mu.Unlock()
	return c.t
}

func (c *fakeClock) Advance(d time.Duration) {
	c.mu.Lock()
	c.t = c.t.Add(d)
	c.mu.Unlock()
}

func newClocked(t *testing.T, capacity int64, np string) (*Store, *fakeClock) {
	t.Helper()
	clk := &fakeClock{t: time.Unix(1_000_000, 0)}
	o := Options{Shards: 1, Capacity: capacity, NewPolicy: lru, Now: clk.Now}
	if np == "fifo" {
		o.NewPolicy = fifo
	}
	s, err := New(o)
	if err != nil {
		t.Fatal(err)
	}
	return s, clk
}

func TestLazyExpiry(t *testing.T) {
	s, clk := newClocked(t, 10, "lru")
	_ = s.Set("a", []byte("1"), 5*time.Second)
	_ = s.Set("b", []byte("1"), 0) // no TTL
	clk.Advance(4 * time.Second)
	if _, ok := s.Get("a"); !ok {
		t.Fatal("a expired early")
	}
	clk.Advance(time.Second) // exactly at the deadline: expired
	if s.Contains("a") {
		t.Fatal("Contains reports an expired key")
	}
	if s.Len() != 2 {
		t.Fatal("Contains must not remove anything")
	}
	if _, ok := s.Get("a"); ok {
		t.Fatal("Get returned an expired key")
	}
	if s.Len() != 1 || s.Used() != 1 {
		t.Fatalf("expired key not removed: len %d used %d", s.Len(), s.Used())
	}
	clk.Advance(100 * 365 * 24 * time.Hour)
	if _, ok := s.Get("b"); !ok {
		t.Fatal("key without TTL expired")
	}
	checkInvariants(t, s)
}

func TestSetOverExpiredKeyIsAFreshInsert(t *testing.T) {
	// FIFO, cap 2. A (ttl 1s), B. After A expires, Set A is a new insert, so
	// A goes behind B; C then evicts B. Were it a hit, FIFO would keep A in
	// front and C would evict A.
	s, clk := newClocked(t, 2, "fifo")
	_ = s.Set("A", []byte("1"), time.Second)
	_ = s.Set("B", []byte("1"), 0)
	clk.Advance(2 * time.Second)
	_ = s.Set("A", []byte("2"), 0)
	_ = s.Set("C", []byte("1"), 0)
	if !s.Contains("A") || s.Contains("B") || !s.Contains("C") {
		t.Fatalf("A %v B %v C %v", s.Contains("A"), s.Contains("B"), s.Contains("C"))
	}
	if v, _ := s.Get("A"); string(v) != "2" {
		t.Fatal("wrong value")
	}
}

func TestUpdateResetsTTL(t *testing.T) {
	s, clk := newClocked(t, 10, "lru")
	_ = s.Set("a", []byte("1"), 2*time.Second)
	clk.Advance(time.Second)
	_ = s.Set("a", []byte("2"), 0) // no TTL any more
	clk.Advance(time.Hour)
	if v, ok := s.Get("a"); !ok || string(v) != "2" {
		t.Fatal("update did not replace the TTL")
	}
}

func TestSweepOnceRemovesOnlyExpired(t *testing.T) {
	s, clk := newClocked(t, 1000, "lru")
	for i := 0; i < 100; i++ {
		ttl := time.Duration(0)
		if i%2 == 0 {
			ttl = time.Second
		}
		_ = s.Set(fmt.Sprintf("k%d", i), []byte("x"), ttl)
	}
	r := rand.New(rand.NewPCG(5, 6))
	if n := s.sweepOnce(r); n != 0 {
		t.Fatalf("removed %d before expiry", n)
	}
	clk.Advance(2 * time.Second)
	s.sweepSample = 10
	if n := s.sweepOnce(r); n > 10 {
		t.Fatalf("sample 10 removed %d", n)
	}
	s.sweepSample = 1000
	s.sweepOnce(r)
	if s.Len() != 50 {
		t.Fatalf("len %d after full sweep, want 50", s.Len())
	}
	for i := 1; i < 100; i += 2 {
		if !s.Contains(fmt.Sprintf("k%d", i)) {
			t.Fatalf("k%d (no TTL) was removed", i)
		}
	}
	checkInvariants(t, s)
	// the policy forgot the swept keys: filling the cache must not panic
	for i := 0; i < 2000; i++ {
		_ = s.Set(fmt.Sprintf("n%d", i), []byte("x"), 0)
	}
	checkInvariants(t, s)
}

func TestBackgroundSweeperAndClose(t *testing.T) {
	s, err := New(Options{Shards: 4, Capacity: 400, NewPolicy: lru,
		SweepInterval: 2 * time.Millisecond})
	if err != nil {
		t.Fatal(err)
	}
	for i := 0; i < 40; i++ {
		_ = s.Set(fmt.Sprintf("k%d", i), []byte("x"), time.Millisecond)
	}
	deadline := time.Now().Add(5 * time.Second)
	for s.Len() > 0 && time.Now().Before(deadline) {
		time.Sleep(5 * time.Millisecond)
	}
	if s.Len() != 0 {
		t.Fatalf("sweeper left %d expired items", s.Len())
	}
	s.Close()
	s.Close() // safe twice
	select {
	case <-s.done:
	default:
		t.Fatal("sweeper goroutine still running after Close")
	}
	_ = s.Set("after", []byte("x"), 0) // still usable
	if !s.Contains("after") {
		t.Fatal("store unusable after Close")
	}
}

func TestCloseWithoutSweeper(t *testing.T) {
	s := newStore(t, 1, 10, CountItems, lru)
	s.Close()
}

func TestBadSweepOptions(t *testing.T) {
	for _, o := range []Options{
		{Shards: 1, Capacity: 10, NewPolicy: lru, SweepInterval: -1},
		{Shards: 1, Capacity: 10, NewPolicy: lru, SweepSample: -3},
	} {
		if _, err := New(o); !errors.Is(err, ErrBadOptions) {
			t.Errorf("%+v: err %v", o, err)
		}
	}
}

// The read-lock Get path (SIEVE) applies lazy expiry like the locked one, and
// a hit through it still reaches the policy.
func TestSharedGetPath(t *testing.T) {
	clk := &fakeClock{t: time.Unix(1_000_000, 0)}
	s, err := New(Options{Shards: 1, Capacity: 3, Now: clk.Now,
		NewPolicy: func(c int64) policy.Policy { return policy.NewSIEVE() }})
	if err != nil {
		t.Fatal(err)
	}
	if s.shards[0].hitter == nil {
		t.Fatal("SIEVE store does not use the read-lock path")
	}
	_ = s.Set("A", []byte("1"), time.Second)
	_ = s.Set("B", []byte("1"), 0)
	_ = s.Set("C", []byte("1"), 0)
	if _, ok := s.Get("B"); !ok { // B visited
		t.Fatal("miss on B")
	}
	clk.Advance(2 * time.Second)
	if _, ok := s.Get("A"); ok || s.Len() != 2 {
		t.Fatalf("expired A: len %d", s.Len())
	}
	_ = s.Set("D", []byte("1"), 0)
	_ = s.Set("E", []byte("1"), 0) // full: B visited survives, C evicted
	if !s.Contains("B") || s.Contains("C") {
		t.Fatal("hit through the read-lock path was lost")
	}
	checkInvariants(t, s)
}
