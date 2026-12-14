package learned

// Cost benchmarks for the Go learned policy (blueprint Phase 8 "cost
// measurement", protocol 13.6, Unit 8B inc 6). Run on a quiet machine with
// results/ENVIRONMENT.md refreshed, 5 repetitions:
//
//	go test -run XXX -bench . -benchmem -count 5 ./internal/policy/learned/
//
// BenchmarkScore:    one model call on one feature row (a decision scores K rows).
// BenchmarkVictim:   one whole eviction decision of a shard holding `items`
//                    keys with real histories: sample K, compute K feature rows,
//                    score them, pick the lowest. The victim is put back, so
//                    every iteration sees the same shard.
// BenchmarkRequest:  one request through a 16-shard store (GET, then SET on a
//                    miss) for the learned policy and for S3-FIFO, its no-model
//                    fallback; the difference is the in-process cost of learning.

import (
	"fmt"
	"math/rand/v2"
	"path/filepath"
	"testing"
	"time"

	"github.com/tanmay2205/adaptive-cache/cache/internal/model"
	"github.com/tanmay2205/adaptive-cache/cache/internal/policy"
	"github.com/tanmay2205/adaptive-cache/cache/internal/store"
)

var benchModels = map[string]string{
	"lr-K16": "W1_zipf_a1.0__f0.1__lr-l3-K16.json",
	"g20-K8": "W1_zipf_a1.0__f0.1__g20-l3-K8.json",
}

func loadBench(b *testing.B, file string) *model.Model {
	b.Helper()
	m, err := model.Load(filepath.Join("..", "..", "..", "..", "results", "unit8b", "models", file), model.FeatureNames)
	if err != nil {
		b.Fatal(err)
	}
	return m
}

// warmPolicy builds one shard policy past switch_at holding n keys, after a
// Zipf-like request stream of 20n requests so the keys have histories.
func warmPolicy(b *testing.B, m *model.Model, n int) *Policy {
	b.Helper()
	mm := *m
	mm.SwitchAt = 0
	p := New(&mm, &Clock{}, int64(n), 1)
	r := rand.New(rand.NewPCG(3, 3))
	held := map[string]bool{}
	for i := 0; i < 20*n; i++ {
		k := fmt.Sprintf("k%d", int(r.ExpFloat64()*float64(n)))
		if held[k] {
			p.OnHit(k, zeroTime)
			continue
		}
		if len(held) >= n {
			v, _ := p.Victim()
			p.OnEvict(v)
			delete(held, v)
		}
		p.OnInsert(k, 1, 0, zeroTime)
		held[k] = true
	}
	return p
}

func BenchmarkScore(b *testing.B) {
	for name, file := range benchModels {
		m := loadBench(b, file)
		p := warmPolicy(b, m, 10000)
		row := make([]float64, len(model.FeatureNames))
		p.feats.Row(p.items[0], p.clock.Now(), row)
		b.Run(name, func(b *testing.B) {
			s := 0.0
			for b.Loop() {
				s += m.Score(row)
			}
			_ = s
		})
	}
}

func BenchmarkVictim(b *testing.B) {
	for name, file := range benchModels {
		m := loadBench(b, file)
		for _, items := range []int{1000, 100000} {
			p := warmPolicy(b, m, items)
			b.Run(fmt.Sprintf("%s/items=%d", name, items), func(b *testing.B) {
				for b.Loop() {
					v, _ := p.Victim()
					_ = v // the shard is unchanged: Victim only chooses
				}
			})
		}
	}
}

func BenchmarkRequest(b *testing.B) {
	keys := make([]string, 1<<20)
	r := rand.New(rand.NewPCG(5, 5))
	for i := range keys {
		keys[i] = fmt.Sprintf("k%d", int(r.ExpFloat64()*200000))
	}
	val := []byte("x")
	run := func(b *testing.B, newPol func(int64) policy.Policy) {
		s, err := store.New(store.Options{Shards: 16, Capacity: 20000, NewPolicy: newPol})
		if err != nil {
			b.Fatal(err)
		}
		for _, k := range keys[:200000] { // fill and pass switch_at
			if _, ok := s.Get(k); !ok {
				_ = s.Set(k, val, 0)
			}
		}
		i := 0
		for b.Loop() {
			k := keys[i&(len(keys)-1)]
			if _, ok := s.Get(k); !ok {
				_ = s.Set(k, val, 0)
			}
			i++
		}
	}
	b.Run("S3-FIFO", func(b *testing.B) {
		run(b, func(c int64) policy.Policy { return policy.NewS3FIFO(c) })
	})
	for name, file := range benchModels {
		m := loadBench(b, file)
		mm := *m
		mm.SwitchAt = 100000
		f, _ := Factory(&mm, 1)
		b.Run("Learned-"+name, func(b *testing.B) { run(b, f) })
	}
}

var zeroTime time.Time
