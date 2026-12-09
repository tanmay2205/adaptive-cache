package store

import (
	"fmt"
	mrand "math/rand"
	"strconv"
	"sync"
	"sync/atomic"
	"testing"
	"time"

	"github.com/tanmay2205/adaptive-cache/cache/internal/policy"
)

// Micro-benchmarks (blueprint Phase 5): Get/Set throughput with exactly 1, 8
// and 64 goroutines. Workload (ASSUMPTION, D-079): keys drawn from Zipf
// s=1.01 over 100,000 keys, generated before the timer starts; 90% Get, 10%
// Set; a Get miss is followed by a Set (read-through, as the server will do).
// Capacity 10,000 items, 16-byte values, no TTL. b.N operations are split
// evenly over the goroutines. hit% is the Get hit ratio during the timed part
// (per-shard eviction changes it as the shard count grows, D-080).

const (
	benchKeys     = 100_000
	benchCapacity = 10_000
	benchStream   = 1 << 20
)

var benchStreamKeys = func() []string {
	r := mrand.New(mrand.NewSource(42))
	z := mrand.NewZipf(r, 1.01, 1, benchKeys-1)
	names := make([]string, benchKeys)
	for i := range names {
		names[i] = "key:" + strconv.Itoa(i)
	}
	out := make([]string, benchStream)
	for i := range out {
		out[i] = names[z.Uint64()]
	}
	return out
}()

func benchStore(b *testing.B, pol string, shards, goroutines int) {
	s, err := New(Options{Shards: shards, Capacity: benchCapacity,
		NewPolicy: func(c int64) policy.Policy { p, _ := policy.New(pol, c); return p }})
	if err != nil {
		b.Fatal(err)
	}
	defer s.Close()
	val := make([]byte, 16)
	for _, k := range benchStreamKeys[:benchCapacity*4] { // warm the cache
		if _, ok := s.Get(k); !ok {
			_ = s.Set(k, val, 0)
		}
	}
	per := b.N / goroutines
	var gets, hits atomic.Int64
	b.ResetTimer()
	start := time.Now()
	var wg sync.WaitGroup
	for g := 0; g < goroutines; g++ {
		wg.Add(1)
		go func(g int) {
			defer wg.Done()
			i := (g * 7919) % benchStream // each goroutine starts elsewhere
			var myGets, myHits int64
			defer func() { gets.Add(myGets); hits.Add(myHits) }()
			for n := 0; n < per; n++ {
				k := benchStreamKeys[i]
				if i++; i == benchStream {
					i = 0
				}
				if n%10 == 9 {
					_ = s.Set(k, val, 0)
				} else {
					myGets++
					if _, ok := s.Get(k); ok {
						myHits++
					} else {
						_ = s.Set(k, val, 0)
					}
				}
			}
		}(g)
	}
	wg.Wait()
	b.StopTimer()
	if el := time.Since(start).Seconds(); el > 0 {
		b.ReportMetric(float64(per*goroutines)/el, "ops/s")
	}
	if g := gets.Load(); g > 0 {
		b.ReportMetric(100*float64(hits.Load())/float64(g), "hit%")
	}
}

func BenchmarkStore(b *testing.B) {
	for _, pol := range []string{"LRU", "SIEVE"} {
		for _, shards := range []int{1, 64, 256} {
			for _, g := range []int{1, 8, 64} {
				b.Run(fmt.Sprintf("%s/shards=%d/goroutines=%d", pol, shards, g),
					func(b *testing.B) { benchStore(b, pol, shards, g) })
			}
		}
	}
}
