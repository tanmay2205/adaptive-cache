// Package learned is the learned eviction policy of the cache engine
// (blueprint Phase 8, Unit 8B): the Go version of sim/policies/learned.py.
//
// On eviction it samples K keys of its shard at random, computes their 12
// features from the past only (model.Features), scores them with an exported
// model (model.Model, loaded at start, no Python at runtime) and evicts the
// lowest keep score (first on a tie, as numpy's argmin). Until the shared
// request counter reaches the model's switch_at (the end of its training
// segment, D-110) it runs S3-FIFO, the fallback of protocol B4, then takes
// over the same cached set.
//
// Time is a request index from one Clock shared by all shard policies of a
// store (D-116): each OnHit or OnInsert is one request. OnDelete neither
// advances the clock nor forgets the key's feature history, because the store
// also calls it for TTL expiry and size changes; a DELETE request does both
// in the simulator but neither here. The agreement traces (R1, W1, W4) have no
// DELETE and run without TTL.
package learned

import (
	"fmt"
	"math/rand/v2"
	"sync/atomic"
	"time"

	"github.com/tanmay2205/adaptive-cache/cache/internal/model"
	"github.com/tanmay2205/adaptive-cache/cache/internal/policy"
)

// missCost is fed as the miss_cost feature: 1.0 on every request of the
// agreement traces, and the models give it weight 0 (D-117).
const missCost = 1.0

// Clock counts requests across all shards of one store.
type Clock struct{ n atomic.Int64 }

// Now is the index of the next request (the number observed so far).
func (c *Clock) Now() int64 { return c.n.Load() }

func (c *Clock) tick() int64 { return c.n.Add(1) - 1 }

// Policy implements policy.Policy, policy.Scorer and policy.ByteObserver.
type Policy struct {
	m        *model.Model
	clock    *Clock
	rng      *rand.Rand
	feats    *model.Features
	fallback *policy.S3FIFO // nil once the model decides
	items    []string
	pos      map[string]int
	bytesKey string
	bytesN   int64
	row      []float64
	cand     []string

	Decisions  int64 // evictions decided by the model
	ModelStart int64 // request index of the first model decision, -1 before
}

// New builds one shard's policy. seed seeds its random sampling.
func New(m *model.Model, clock *Clock, capacity int64, seed uint64) *Policy {
	p := &Policy{m: m, clock: clock, rng: rand.New(rand.NewPCG(seed, 0x8b)),
		feats: model.NewFeatures(m.WindowW), pos: map[string]int{},
		row: make([]float64, len(model.FeatureNames)), ModelStart: -1}
	if m.SwitchAt > 0 {
		p.fallback = policy.NewS3FIFO(capacity)
	}
	return p
}

// Factory returns a store.Options.NewPolicy function: every shard gets its own
// policy, all sharing one Clock; shard i is seeded with seed*1000 + i.
func Factory(m *model.Model, seed uint64) (func(capacity int64) policy.Policy, *Clock) {
	clock := &Clock{}
	var i atomic.Uint64
	return func(capacity int64) policy.Policy {
		return New(m, clock, capacity, seed*1000+i.Add(1)-1)
	}, clock
}

// Name follows the simulator: Learned-<config>-<label>-K<K>.
func (p *Policy) Name() string { return fmt.Sprintf("Learned-%s-%s-K%d", p.m.Config, p.m.Label, p.m.K) }

// ObserveBytes records the byte length the next OnHit or OnInsert of key uses.
func (p *Policy) ObserveBytes(key string, n int64) { p.bytesKey, p.bytesN = key, n }

func (p *Policy) observe(key string, size int64) {
	t := p.clock.tick()
	if p.fallback != nil && t >= p.m.SwitchAt {
		p.fallback = nil
	}
	if key == p.bytesKey {
		size = p.bytesN
	}
	p.feats.Access(key, size, missCost, t)
}

func (p *Policy) OnHit(key string, now time.Time) {
	if p.fallback != nil {
		p.fallback.OnHit(key, now)
	}
	p.observe(key, 1)
}

func (p *Policy) OnInsert(key string, size int64, cost time.Duration, now time.Time) {
	p.pos[key] = len(p.items)
	p.items = append(p.items, key)
	if p.fallback != nil {
		p.fallback.OnInsert(key, size, cost, now)
	}
	p.observe(key, size)
}

func (p *Policy) Victim() (string, bool) {
	t := p.clock.Now()
	if p.fallback != nil && t >= p.m.SwitchAt {
		p.fallback = nil
	}
	if p.fallback != nil {
		return p.fallback.Victim()
	}
	n := len(p.items)
	if n == 0 {
		return "", false
	}
	p.cand = p.cand[:0]
	if n <= p.m.K {
		p.cand = append(p.cand, p.items...)
	} else {
		for len(p.cand) < p.m.K { // distinct keys; K is small next to n
			k := p.items[p.rng.IntN(n)]
			dup := false
			for _, c := range p.cand {
				if c == k {
					dup = true
					break
				}
			}
			if !dup {
				p.cand = append(p.cand, k)
			}
		}
	}
	if p.ModelStart < 0 {
		p.ModelStart = t
	}
	p.Decisions++
	best, bestScore := 0, 0.0
	for i, k := range p.cand {
		p.feats.Row(k, t, p.row)
		if s := p.m.Score(p.row); i == 0 || s < bestScore {
			best, bestScore = i, s
		}
	}
	return p.cand[best], true
}

// Score is the model's keep score of key now (higher = keep), the value
// Victim compares; policy.Scorer. Time is the shared request counter, so the
// wall-clock argument is ignored. Like the other methods it must be called
// under the shard's lock. A key with no history scores with all features
// missing.
func (p *Policy) Score(key string, _ time.Time) float64 {
	p.feats.Row(key, p.clock.Now(), p.row)
	return p.m.Score(p.row)
}

func (p *Policy) remove(key string) {
	i, ok := p.pos[key]
	if !ok {
		return
	}
	delete(p.pos, key)
	last := p.items[len(p.items)-1]
	p.items = p.items[:len(p.items)-1]
	if last != key {
		p.items[i] = last
		p.pos[last] = i
	}
}

func (p *Policy) OnEvict(key string) {
	p.remove(key)
	if p.fallback != nil {
		p.fallback.OnEvict(key)
	}
}

func (p *Policy) OnDelete(key string) {
	p.remove(key)
	if p.fallback != nil {
		p.fallback.OnDelete(key)
	}
}

// FeatureKeys is the number of keys with a feature history (memory cost).
func (p *Policy) FeatureKeys() int { return p.feats.Len() }
