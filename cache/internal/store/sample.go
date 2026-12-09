package store

import "math/rand/v2"

// sample returns up to k distinct cached keys of the shard chosen uniformly
// at random, in O(k) time whatever the shard's size (partial Fisher-Yates on
// the key slice; positions are swapped in place and idx is kept in step).
// Used by the TTL sweeper and, later, by sampled eviction (Phases 8, 11).
// Caller holds sh.mu for writing, because the key order changes.
func (sh *shard) sample(k int, r *rand.Rand) []string {
	n := len(sh.keys)
	if k > n {
		k = n
	}
	out := make([]string, 0, k)
	for i := 0; i < k; i++ {
		j := i + r.IntN(n-i)
		a, b := sh.keys[i], sh.keys[j]
		sh.keys[i], sh.keys[j] = b, a
		sh.idx[b], sh.idx[a] = i, j
		out = append(out, b)
	}
	return out
}
