package model

import (
	"fmt"
	"sort"
)

// Missing marks a feature with no history yet (ml.features.MISSING).
const Missing = -1.0

// keyHist is one key's access history (ml.features._Key).
type keyHist struct {
	times []int64 // access indices, increasing; times[head:] are kept
	head  int
	first int64
	size  int64
	cost  float64
}

// Features is the Go port of ml.features.FeatureState. Time is a request
// index. Access and Delete must be called in increasing time order; the
// times need not be consecutive, because with one shared request counter a
// shard sees only its own keys' requests (D-116). Features(key, t) uses only
// accesses with index < t, so asking at the index of the request being
// served cannot see that request or any later one.
//
// The state is unbounded, as in the simulator: a key is forgotten only on
// Delete (D-116). Not safe for concurrent use (the store's shard lock covers it).
type Features struct {
	w, keep int64
	keys    map[string]*keyHist
	last    int64 // index of the latest observed request, -1 before any
}

// NewFeatures returns an empty state with window unit w (window_W of the model file).
func NewFeatures(w int64) *Features {
	if w < 1 {
		panic("model: feature window must be >= 1")
	}
	return &Features{w: w, keep: 15 * w, keys: map[string]*keyHist{}, last: -1}
}

func (f *Features) order(t int64) {
	if t <= f.last {
		panic(fmt.Sprintf("model: requests must be observed in increasing order: got %d after %d", t, f.last))
	}
	f.last = t
}

// Access records a GET or SET of key at request index t.
func (f *Features) Access(key string, size int64, cost float64, t int64) {
	f.order(t)
	k := f.keys[key]
	if k == nil {
		k = &keyHist{first: t}
		f.keys[key] = k
	}
	k.times = append(k.times, t)
	k.size, k.cost = size, cost
	// Trim accesses older than the largest window but keep the last 4 (they
	// give gap1..gap3); amortise the copy (same rule as the simulator).
	if k.head > 64 && k.head > len(k.times)/2 {
		k.times = append([]int64(nil), k.times[k.head:]...)
		k.head = 0
	}
	for limit := len(k.times) - 4; k.head < limit && k.times[k.head] < t-f.keep; {
		k.head++
	}
}

// Delete forgets key (a DELETE request at index t): afterwards it looks never seen.
func (f *Features) Delete(key string, t int64) {
	f.order(t)
	delete(f.keys, key)
}

// Len is the number of keys with a history.
func (f *Features) Len() int { return len(f.keys) }

// Row writes the 12 features of key at time t into out, in FeatureNames order.
// t must be later than every observed request.
func (f *Features) Row(key string, t int64, out []float64) {
	if t <= f.last {
		panic(fmt.Sprintf("model: features asked at %d, not after the latest request %d", t, f.last))
	}
	k := f.keys[key]
	if k == nil {
		copy(out, []float64{Missing, 0, 0, 0, Missing, Missing, Missing, Missing, Missing, Missing, Missing, 0})
		return
	}
	ts := k.times
	n := len(ts)
	out[0] = float64(t - ts[n-1])
	for i, span := range [3]int64{f.w, 5 * f.w, f.keep} {
		lo := k.head + sort.Search(n-k.head, func(j int) bool { return ts[k.head+j] >= t-span })
		out[1+i] = float64(n - lo)
	}
	sum, cnt := int64(0), 0
	for i := 0; i < 3; i++ {
		if n >= i+2 {
			g := ts[n-1-i] - ts[n-2-i]
			out[4+i] = float64(g)
			sum += g
			cnt++
		} else {
			out[4+i] = Missing
		}
	}
	if cnt > 0 {
		out[7] = float64(sum) / float64(cnt)
	} else {
		out[7] = Missing
	}
	out[8], out[9], out[10], out[11] = float64(k.size), float64(t-k.first), k.cost, 0
}
