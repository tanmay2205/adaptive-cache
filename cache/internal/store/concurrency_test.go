package store

import (
	"bytes"
	"fmt"
	"math/rand/v2"
	"sync"
	"testing"
	"time"

	"github.com/tanmay2205/adaptive-cache/cache/internal/policy"
)

// hammer runs workers goroutines doing mixed operations on a small key space
// (so they collide), with TTLs and a running sweeper. Run under -race, it
// checks for data races; afterwards the shard bookkeeping must still agree.
func hammer(t *testing.T, pol string, shards int, mode Mode) {
	s, err := New(Options{Shards: shards, Capacity: 256, Mode: mode,
		NewPolicy:     func(c int64) policy.Policy { p, _ := policy.New(pol, c); return p },
		SweepInterval: time.Millisecond, SweepSample: 8})
	if err != nil {
		t.Fatal(err)
	}
	const workers, ops = 16, 3000
	var wg sync.WaitGroup
	for w := 0; w < workers; w++ {
		wg.Add(1)
		go func(seed uint64) {
			defer wg.Done()
			r := rand.New(rand.NewPCG(seed, 99))
			for i := 0; i < ops; i++ {
				k := fmt.Sprintf("k%d", r.IntN(500))
				switch r.IntN(10) {
				case 0:
					s.Delete(k)
				case 1, 2, 3:
					ttl := time.Duration(0)
					if r.IntN(2) == 0 {
						ttl = time.Duration(r.IntN(3)) * time.Millisecond
					}
					_ = s.Set(k, bytes.Repeat([]byte{'v'}, 1+r.IntN(8)), ttl)
				case 4:
					s.Contains(k)
				case 5:
					s.Len()
					s.Used()
				default:
					s.Get(k)
				}
			}
		}(uint64(w))
	}
	wg.Wait()
	s.Close() // stop the sweeper before reading shard internals
	checkInvariants(t, s)
}

func TestConcurrentOneShard(t *testing.T)   { hammer(t, "LRU", 1, CountItems) }
func TestConcurrentManyShards(t *testing.T) { hammer(t, "LRU", 16, CountItems) }
func TestConcurrentBytes(t *testing.T)      { hammer(t, "LRU", 16, CountBytes) }

// Every policy, including those whose hits run under the read lock (D-079).
func TestConcurrentAllPolicies(t *testing.T) {
	for _, name := range policy.Names() {
		t.Run(name, func(t *testing.T) {
			hammer(t, name, 1, CountItems)
			hammer(t, name, 8, CountBytes)
		})
	}
}

// A reader never sees a half-written value: every Get returns one of the
// complete values some writer stored.
func TestConcurrentValuesAreWhole(t *testing.T) {
	s := newStore(t, 1, 10, CountItems, lru)
	vals := [][]byte{bytes.Repeat([]byte{'a'}, 64), bytes.Repeat([]byte{'b'}, 64)}
	_ = s.Set("k", vals[0], 0)
	var wg sync.WaitGroup
	stop := make(chan struct{})
	for w := 0; w < 4; w++ {
		wg.Add(1)
		go func(w int) {
			defer wg.Done()
			for i := 0; ; i++ {
				select {
				case <-stop:
					return
				default:
					_ = s.Set("k", vals[(i+w)%2], 0)
				}
			}
		}(w)
	}
	for i := 0; i < 5000; i++ {
		v, ok := s.Get("k")
		if !ok || !(bytes.Equal(v, vals[0]) || bytes.Equal(v, vals[1])) {
			close(stop)
			wg.Wait()
			t.Fatalf("got %q %v", v, ok)
		}
	}
	close(stop)
	wg.Wait()
}
