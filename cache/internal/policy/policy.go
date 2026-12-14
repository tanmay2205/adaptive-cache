// Package policy holds the eviction policies of the cache engine. Every
// policy implements Policy (blueprint 3.3), with the same method names as the
// Python simulator (sim/runner.py) so the two can be compared line by line.
//
// A policy only orders keys; the store owns the data. The store calls
// OnInsert for a new key, OnHit when a cached key is read, Victim to ask who
// should leave next, then OnEvict for that key, and OnDelete when a key is
// removed for another reason (DELETE or TTL expiry). A policy is not safe for
// concurrent use: the store calls it under the shard lock.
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

// Scorer is an optional capability of policies that can score items.
type Scorer interface {
	Score(key string, now time.Time) float64
}

// ByteObserver is an optional capability of policies that need each object's
// byte length even when capacity is counted in objects (the learned policy's
// `size` feature, D-117). The store calls ObserveBytes with the stored
// value's length just before OnHit and before OnInsert, and only for a
// policy that implements it.
type ByteObserver interface {
	ObserveBytes(key string, n int64)
}
