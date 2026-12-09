// Package policy holds the eviction policies of the cache engine. Every
// policy implements Policy (blueprint 3.3), with the same method names as the
// Python simulator (sim/runner.py) so the two can be compared line by line.
//
// A policy only orders keys; the store owns the data. The store calls
// OnInsert for a new key, OnHit when a cached key is read, Victim to ask who
// should leave next, then OnEvict for that key, and OnDelete when a key is
// removed for another reason (DELETE or TTL expiry). A policy is not safe for
// concurrent use: the store calls it under the shard's write lock. The one
// exception is ConcurrentHit (below), called under the read lock.
package policy

import "time"

// Policy decides eviction order.
type Policy interface {
	OnHit(key string, now time.Time)
	OnInsert(key string, size int64, cost time.Duration, now time.Time)
	Victim() (key string, ok bool) // ok is false when the policy holds no key
	OnEvict(key string)
	OnDelete(key string)
	Name() string
}

// ConcurrentHitter is an optional capability (D-079). A policy implements it
// when its hit update only sets a flag or raises a counter, done with atomic
// operations, and reads its other state without changing it. The store then
// calls ConcurrentHit under the shard's read lock, so many readers of one
// shard run in parallel; ConcurrentHit may run alongside other ConcurrentHit
// calls but never alongside the other methods. It must have the same effect
// on later decisions as OnHit. LRU and LFU cannot implement it: their hit
// moves the key in a list.
type ConcurrentHitter interface {
	ConcurrentHit(key string, now time.Time)
}

// Scorer is an optional capability of policies that can score items.
type Scorer interface {
	Score(key string, now time.Time) float64
}
