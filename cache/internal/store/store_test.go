package store

import (
	"errors"
	"fmt"
	"math/rand/v2"
	"strings"
	"testing"

	"github.com/tanmay2205/adaptive-cache/cache/internal/policy"
)

func newStore(t *testing.T, shards int, capacity int64, mode Mode, np func(int64) policy.Policy) *Store {
	t.Helper()
	s, err := New(Options{Shards: shards, Capacity: capacity, Mode: mode, NewPolicy: np})
	if err != nil {
		t.Fatal(err)
	}
	return s
}

func lru(int64) policy.Policy  { return policy.NewLRU() }
func fifo(int64) policy.Policy { return policy.NewFIFO() }

// access is one cache request as the simulator sees it: a hit, or a miss
// followed by an insert.
func access(s *Store, key string) string {
	if _, ok := s.Get(key); ok {
		return "H"
	}
	if err := s.Set(key, []byte(key), 0); err != nil {
		panic(err)
	}
	return "m"
}

func trace(s *Store, keys string) string {
	var b strings.Builder
	for _, k := range strings.Fields(keys) {
		b.WriteString(access(s, k))
	}
	return b.String()
}

func TestGetSetDeleteContains(t *testing.T) {
	s := newStore(t, 4, 100, CountItems, lru)
	if _, ok := s.Get("a"); ok {
		t.Fatal("hit on empty store")
	}
	in := []byte("v1")
	if err := s.Set("a", in, 0); err != nil {
		t.Fatal(err)
	}
	in[0] = 'X' // the store keeps its own copy
	if v, ok := s.Get("a"); !ok || string(v) != "v1" {
		t.Fatalf("Get = %q %v, want v1", v, ok)
	}
	_ = s.Set("a", []byte("v2"), 0)
	if v, _ := s.Get("a"); string(v) != "v2" || s.Len() != 1 {
		t.Fatalf("update: got %q len %d", v, s.Len())
	}
	if !s.Contains("a") || !s.Delete("a") || s.Contains("a") || s.Delete("a") {
		t.Fatal("Delete/Contains wrong")
	}
	if s.Len() != 0 || s.Used() != 0 {
		t.Fatalf("after delete: len %d used %d", s.Len(), s.Used())
	}
}

func TestOneShardMatchesSimulatorHandTraces(t *testing.T) {
	// Same answers as sim/tests/test_classic.py and internal/policy tests.
	if got := trace(newStore(t, 1, 2, CountItems, lru), "A B A C A"); got != "mmHmH" {
		t.Errorf("LRU got %s", got)
	}
	if got := trace(newStore(t, 1, 2, CountItems, fifo), "A B A C A"); got != "mmHmm" {
		t.Errorf("FIFO got %s", got)
	}
	s := newStore(t, 1, 3, CountItems, lru)
	if got := trace(s, "A B C A D C E A"); got != "mmmHmHmm" {
		t.Errorf("LRU cap 3 got %s", got)
	}
	// evicted B, A, D in that order: C, E, A remain
	for k, want := range map[string]bool{"A": true, "C": true, "E": true, "B": false, "D": false} {
		if s.Contains(k) != want {
			t.Errorf("Contains(%s) = %v", k, !want)
		}
	}
}

func TestSetOfCachedKeyIsAHit(t *testing.T) {
	// LRU: A, B, then Set A again (a hit: A becomes most recent), C evicts B
	s := newStore(t, 1, 2, CountItems, lru)
	_ = s.Set("A", []byte("1"), 0)
	_ = s.Set("B", []byte("1"), 0)
	_ = s.Set("A", []byte("2"), 0)
	_ = s.Set("C", []byte("1"), 0)
	if !s.Contains("A") || s.Contains("B") {
		t.Fatal("update did not count as a hit")
	}
}

func TestCapacitySplitAndBadOptions(t *testing.T) {
	s := newStore(t, 4, 10, CountItems, lru)
	var caps []int64
	var sum int64
	for _, sh := range s.shards {
		caps = append(caps, sh.capacity)
		sum += sh.capacity
	}
	if fmt.Sprint(caps) != "[3 3 2 2]" || sum != 10 {
		t.Fatalf("caps %v", caps)
	}
	bad := []Options{
		{Shards: 4, Capacity: 3, NewPolicy: lru}, // under 1 per shard
		{Shards: 4, Capacity: 100},               // no policy
		{Shards: -1, Capacity: 100, NewPolicy: lru},
		{Shards: 1, Capacity: 10, NewPolicy: lru, Mode: Mode(7)},
	}
	for i, o := range bad {
		if _, err := New(o); !errors.Is(err, ErrBadOptions) {
			t.Errorf("case %d: err = %v", i, err)
		}
	}
	if d, _ := New(Options{Capacity: 640, NewPolicy: lru}); len(d.shards) != 64 {
		t.Error("default shard count is not 64")
	}
}

func TestByteCapacity(t *testing.T) {
	s := newStore(t, 1, 10, CountBytes, fifo)
	for _, k := range []string{"a", "b", "c"} {
		if err := s.Set(k, []byte("1234"), 0); err != nil {
			t.Fatal(err)
		}
	}
	if s.Contains("a") || s.Used() != 8 { // c needed room: a (oldest) left
		t.Fatalf("used %d, a cached %v", s.Used(), s.Contains("a"))
	}
	if err := s.Set("b", []byte("12345678901"), 0); !errors.Is(err, ErrTooLarge) {
		t.Fatalf("too large: err %v", err)
	}
	if v, _ := s.Get("b"); string(v) != "1234" {
		t.Fatal("rejected Set changed the old value")
	}
	_ = s.Set("b", []byte("123456"), 0) // size change: remove + insert
	if s.Used() != 10 || !s.Contains("b") || !s.Contains("c") {
		t.Fatalf("after resize: used %d", s.Used())
	}
	_ = s.Set("d", []byte("1"), 0) // FIFO: c is now oldest (b was reinserted)
	if s.Contains("c") || !s.Contains("b") || s.Used() != 7 {
		t.Fatalf("after d: used %d c %v b %v", s.Used(), s.Contains("c"), s.Contains("b"))
	}
}

// checkInvariants verifies that items, keys, idx and used agree in every shard
// and that no shard is over capacity. It takes each shard's read lock.
func checkInvariants(t *testing.T, s *Store) {
	t.Helper()
	for n, sh := range s.shards {
		sh.mu.RLock()
		defer sh.mu.RUnlock()
		var used int64
		for k, it := range sh.items {
			used += it.size
			if i, ok := sh.idx[k]; !ok || sh.keys[i] != k {
				t.Fatalf("shard %d: key %q not indexed", n, k)
			}
		}
		if len(sh.keys) != len(sh.items) || len(sh.idx) != len(sh.items) ||
			used != sh.used || sh.used > sh.capacity {
			t.Fatalf("shard %d: keys %d idx %d items %d used %d/%d cap %d", n,
				len(sh.keys), len(sh.idx), len(sh.items), sh.used, used, sh.capacity)
		}
	}
}

func TestRandomOpsKeepInvariants(t *testing.T) {
	r := rand.New(rand.NewPCG(1, 2))
	for _, mode := range []Mode{CountItems, CountBytes} {
		s := newStore(t, 8, 400, mode, lru)
		for i := 0; i < 20000; i++ {
			k := fmt.Sprintf("k%d", r.IntN(300))
			switch r.IntN(10) {
			case 0:
				s.Delete(k)
			case 1, 2, 3:
				_ = s.Set(k, make([]byte, 1+r.IntN(40)), 0)
			default:
				s.Get(k)
			}
		}
		checkInvariants(t, s)
	}
}

func TestSampleDistinctAndConsistent(t *testing.T) {
	s := newStore(t, 1, 1000, CountItems, lru)
	for i := 0; i < 50; i++ {
		_ = s.Set(fmt.Sprintf("k%d", i), []byte("x"), 0)
	}
	sh := s.shards[0]
	r := rand.New(rand.NewPCG(3, 4))
	seen := map[string]int{}
	for round := 0; round < 2000; round++ {
		got := sh.sample(5, r)
		dup := map[string]bool{}
		for _, k := range got {
			if dup[k] || sh.items[k] == nil {
				t.Fatalf("sample %v has a duplicate or unknown key", got)
			}
			dup[k] = true
			seen[k]++
		}
	}
	checkInvariants(t, s)
	// Every key picked; expected 2000*5/50 = 200 each, allow a wide band.
	for i := 0; i < 50; i++ {
		if c := seen[fmt.Sprintf("k%d", i)]; c < 120 || c > 280 {
			t.Errorf("k%d sampled %d times", i, c)
		}
	}
	if got := sh.sample(80, r); len(got) != 50 {
		t.Errorf("k > n returned %d keys", len(got))
	}
}

func TestKeysSpreadOverShards(t *testing.T) {
	s := newStore(t, 64, 64000, CountItems, lru)
	for i := 0; i < 10000; i++ {
		_ = s.Set(fmt.Sprintf("user:%d", i), []byte("x"), 0)
	}
	for n, sh := range s.shards {
		if len(sh.items) < 80 || len(sh.items) > 240 { // mean 156
			t.Errorf("shard %d holds %d keys", n, len(sh.items))
		}
	}
}

// Every policy keeps the store consistent under random Get/Set/Delete in both
// capacity modes (the store panics if a policy names a key it does not hold).
func TestRandomOpsAllPolicies(t *testing.T) {
	for _, name := range policy.Names() {
		for _, mode := range []Mode{CountItems, CountBytes} {
			np := func(c int64) policy.Policy { p, _ := policy.New(name, c); return p }
			s := newStore(t, 4, 300, mode, np)
			r := rand.New(rand.NewPCG(7, uint64(mode)))
			for i := 0; i < 20000; i++ {
				k := fmt.Sprintf("k%d", r.IntN(400))
				switch r.IntN(10) {
				case 0:
					s.Delete(k)
				case 1, 2, 3:
					_ = s.Set(k, make([]byte, r.IntN(30)), 0) // size 0 allowed
				default:
					if _, ok := s.Get(k); !ok {
						_ = s.Set(k, make([]byte, 1+r.IntN(30)), 0)
					}
				}
			}
			checkInvariants(t, s)
			if s.Len() == 0 {
				t.Errorf("%s mode %d: empty store", name, mode)
			}
		}
	}
}
