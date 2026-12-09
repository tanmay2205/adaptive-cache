// Package store is the sharded in-memory cache of one node (blueprint Phase
// 5, Unit 5A). Keys are spread over N shards by an FNV-1a hash; each shard has
// its own lock, map, capacity share and eviction policy (per-shard policy,
// D-073). The store never calls anything slow while holding a lock.
package store

import (
	"errors"
	"sync"
	"time"

	"github.com/tanmay2205/adaptive-cache/cache/internal/policy"
)

// Mode says what capacity counts.
type Mode int

const (
	// CountItems: every item uses 1 unit of capacity.
	CountItems Mode = iota
	// CountBytes: an item uses len(value) units (key and overhead excluded,
	// as in the simulator's object size).
	CountBytes
)

// Errors returned by New and Set.
var (
	ErrBadOptions = errors.New("store: invalid options")
	ErrTooLarge   = errors.New("store: item larger than its shard's capacity")
)

// Options configures a Store.
type Options struct {
	Shards    int                                // default 64
	Capacity  int64                              // total, split over the shards; required
	Mode      Mode                               // CountItems (default) or CountBytes
	NewPolicy func(capacity int64) policy.Policy // one per shard, given the shard's capacity share; required
	Now       func() time.Time                   // clock; default time.Now (tests pass a fake)

	// SweepInterval > 0 starts a background goroutine that, every interval,
	// samples SweepSample keys per shard (default 20) and deletes the expired
	// ones. 0 means lazy expiry only. Call Close to stop it.
	SweepInterval time.Duration
	SweepSample   int
}

// Store is safe for concurrent use.
type Store struct {
	shards []*shard
	mode   Mode
	now    func() time.Time

	sweepSample int
	stop        chan struct{}
	done        chan struct{}
	closeOnce   sync.Once
}

type item struct {
	value     []byte
	size      int64     // capacity units used: 1 or len(value)
	expiresAt time.Time // zero: no expiry
}

type shard struct {
	mu       sync.RWMutex
	items    map[string]*item
	keys     []string       // every cached key, any order (for sampling)
	idx      map[string]int // key -> position in keys
	used     int64
	capacity int64
	pol      policy.Policy
	hitter   policy.ConcurrentHitter // pol, if hits can run under the read lock (D-079)
}

// New builds a store. Capacity is split as evenly as possible: each shard
// gets Capacity/Shards and the first Capacity%Shards shards get one more.
func New(o Options) (*Store, error) {
	if o.Shards == 0 {
		o.Shards = 64
	}
	if o.Now == nil {
		o.Now = time.Now
	}
	if o.SweepSample == 0 {
		o.SweepSample = 20
	}
	if o.Shards < 1 || o.NewPolicy == nil || o.SweepInterval < 0 || o.SweepSample < 1 || o.Capacity/int64(o.Shards) < 1 ||
		(o.Mode != CountItems && o.Mode != CountBytes) {
		return nil, ErrBadOptions
	}
	s := &Store{shards: make([]*shard, o.Shards), mode: o.Mode, now: o.Now,
		sweepSample: o.SweepSample}
	base, extra := o.Capacity/int64(o.Shards), o.Capacity%int64(o.Shards)
	for i := range s.shards {
		c := base
		if int64(i) < extra {
			c++
		}
		s.shards[i] = &shard{items: map[string]*item{}, idx: map[string]int{},
			capacity: c, pol: o.NewPolicy(c)}
		s.shards[i].hitter, _ = s.shards[i].pol.(policy.ConcurrentHitter)
	}
	if o.SweepInterval > 0 {
		s.stop, s.done = make(chan struct{}), make(chan struct{})
		go s.sweeper(o.SweepInterval)
	}
	return s, nil
}

// expired reports whether it has a TTL that has run out at now.
func (it *item) expired(now time.Time) bool {
	return !it.expiresAt.IsZero() && !now.Before(it.expiresAt)
}

// fnv1a is the 64-bit FNV-1a hash of a string, written out so that hashing
// does not allocate.
func fnv1a(key string) uint64 {
	h := uint64(14695981039346656037)
	for i := 0; i < len(key); i++ {
		h ^= uint64(key[i])
		h *= 1099511628211
	}
	return h
}

func (s *Store) shardFor(key string) *shard {
	return s.shards[fnv1a(key)%uint64(len(s.shards))]
}

// Get returns the value and true on a hit. The returned slice is shared with
// the store and must not be modified. If the shard's policy implements
// ConcurrentHitter, a hit needs only the read lock; otherwise Get takes the
// write lock, because the hit changes the policy (LRU moves the key).
func (s *Store) Get(key string) ([]byte, bool) {
	sh := s.shardFor(key)
	now := s.now()
	if sh.hitter != nil {
		return sh.getShared(key, now)
	}
	sh.mu.Lock()
	defer sh.mu.Unlock()
	it, ok := sh.items[key]
	if !ok {
		return nil, false
	}
	if it.expired(now) { // lazy expiry: an expired item is a miss
		sh.remove(key)
		sh.pol.OnDelete(key)
		return nil, false
	}
	sh.pol.OnHit(key, now)
	return it.value, true
}

// Set stores a copy of value under key. ttl <= 0 means no expiry. A key
// already cached with the same size is updated in place and counts as a hit
// for the policy (as in the simulator); a size change in byte mode is a
// remove followed by a fresh insert (D-073). An item larger than its shard's
// capacity is not stored and ErrTooLarge is returned; an older value under
// the same key is then left as it was.
func (s *Store) Set(key string, value []byte, ttl time.Duration) error {
	sh := s.shardFor(key)
	now := s.now()
	v := append([]byte(nil), value...)
	size := int64(1)
	if s.mode == CountBytes {
		size = int64(len(v))
	}
	if size > sh.capacity {
		return ErrTooLarge
	}
	var exp time.Time
	if ttl > 0 {
		exp = now.Add(ttl)
	}
	sh.mu.Lock()
	defer sh.mu.Unlock()
	if it, ok := sh.items[key]; ok {
		if it.size == size && !it.expired(now) {
			it.value, it.expiresAt = v, exp
			sh.pol.OnHit(key, now)
			return nil
		}
		sh.remove(key)
		sh.pol.OnDelete(key)
	}
	for sh.used+size > sh.capacity {
		victim, ok := sh.pol.Victim()
		if !ok {
			panic("store: policy has no victim but the shard is full")
		}
		if _, held := sh.items[victim]; !held {
			panic("store: policy chose a key the shard does not hold: " + victim)
		}
		sh.remove(victim)
		sh.pol.OnEvict(victim)
	}
	sh.add(key, &item{value: v, size: size, expiresAt: exp})
	sh.pol.OnInsert(key, size, 0, now)
	return nil
}

// Delete removes key and reports whether it was cached.
func (s *Store) Delete(key string) bool {
	sh := s.shardFor(key)
	sh.mu.Lock()
	defer sh.mu.Unlock()
	if _, ok := sh.items[key]; !ok {
		return false
	}
	sh.remove(key)
	sh.pol.OnDelete(key)
	return true
}

// Contains reports whether key is cached and not expired, without touching
// the policy or removing anything, so it needs only the read lock.
func (s *Store) Contains(key string) bool {
	sh := s.shardFor(key)
	now := s.now()
	sh.mu.RLock()
	defer sh.mu.RUnlock()
	it, ok := sh.items[key]
	return ok && !it.expired(now)
}

// Len returns the number of stored items and Used the capacity units in use.
// Both include expired items that no Get or sweep has removed yet.
func (s *Store) Len() int {
	n := 0
	for _, sh := range s.shards {
		sh.mu.RLock()
		n += len(sh.items)
		sh.mu.RUnlock()
	}
	return n
}

func (s *Store) Used() int64 {
	var u int64
	for _, sh := range s.shards {
		sh.mu.RLock()
		u += sh.used
		sh.mu.RUnlock()
	}
	return u
}

// add and remove keep items, keys, idx and used in step. Caller holds mu.
func (sh *shard) add(key string, it *item) {
	sh.items[key] = it
	sh.idx[key] = len(sh.keys)
	sh.keys = append(sh.keys, key)
	sh.used += it.size
}

func (sh *shard) remove(key string) {
	it := sh.items[key]
	delete(sh.items, key)
	sh.used -= it.size
	i := sh.idx[key]
	last := sh.keys[len(sh.keys)-1]
	sh.keys[i] = last // swap-delete: move the last key into the hole
	sh.idx[last] = i
	sh.keys = sh.keys[:len(sh.keys)-1]
	delete(sh.idx, key)
}

// getShared is Get for policies with a concurrent hit path: lookup and hit
// under the read lock. An expired item needs the write lock to be removed;
// it is looked up again there, since another goroutine may have changed it.
func (sh *shard) getShared(key string, now time.Time) ([]byte, bool) {
	sh.mu.RLock()
	it, ok := sh.items[key]
	if !ok {
		sh.mu.RUnlock()
		return nil, false
	}
	if !it.expired(now) {
		sh.hitter.ConcurrentHit(key, now)
		v := it.value
		sh.mu.RUnlock()
		return v, true
	}
	sh.mu.RUnlock()
	sh.mu.Lock()
	defer sh.mu.Unlock()
	if it, ok := sh.items[key]; ok && it.expired(now) {
		sh.remove(key)
		sh.pol.OnDelete(key)
	}
	return nil, false
}
