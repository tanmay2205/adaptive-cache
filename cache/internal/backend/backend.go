// Package backend is the fake slow database behind the cache (blueprint
// Phase 6). Every key exists. A key belongs to one cost class, chosen by a
// hash of the key, so a key always costs the same; each class has a base
// delay, and every request gets uniform jitter of +-Jitter around it.
package backend

import (
	"encoding/binary"
	"encoding/json"
	"math/rand/v2"
	"net/http"
	"strconv"
	"sync/atomic"
	"time"
)

// Options configures the backend.
type Options struct {
	Delays      []time.Duration // base delay per class; default 5ms, 20ms, 100ms
	Jitter      float64         // fraction, e.g. 0.1 = +-10%; 0 = none
	DefaultSize int             // value size when the request gives none; default 100
	Sleep       func(time.Duration)
}

// Backend serves GET /v1/obj?key=K[&size=N] and GET /stats.
type Backend struct {
	o     Options
	calls atomic.Int64
}

func New(o Options) *Backend {
	if len(o.Delays) == 0 {
		o.Delays = []time.Duration{5 * time.Millisecond, 20 * time.Millisecond, 100 * time.Millisecond}
	}
	if o.DefaultSize <= 0 {
		o.DefaultSize = 100
	}
	if o.Sleep == nil {
		o.Sleep = time.Sleep
	}
	return &Backend{o: o}
}

// Class returns the cost class of a key (FNV-1a mod number of classes).
func (b *Backend) Class(key string) int {
	h := uint64(14695981039346656037)
	for i := 0; i < len(key); i++ {
		h ^= uint64(key[i])
		h *= 1099511628211
	}
	return int(h % uint64(len(b.o.Delays)))
}

// Delay is the delay for one request of key: the class delay with jitter.
func (b *Backend) Delay(key string) time.Duration {
	d := b.o.Delays[b.Class(key)]
	if b.o.Jitter > 0 && d > 0 {
		f := 1 + b.o.Jitter*(2*rand.Float64()-1)
		d = time.Duration(float64(d) * f)
	}
	return d
}

// Calls is the number of object requests served so far.
func (b *Backend) Calls() int64 { return b.calls.Load() }

// Value builds the value of key with n bytes: deterministic, so a test can
// check that the cache returned the right bytes.
func Value(key string, n int) []byte {
	v := make([]byte, n)
	var seed [8]byte
	h := uint64(14695981039346656037)
	for i := 0; i < len(key); i++ {
		h = (h ^ uint64(key[i])) * 1099511628211
	}
	binary.LittleEndian.PutUint64(seed[:], h)
	for i := range v {
		v[i] = 'a' + (seed[i%8]+byte(i))%26
	}
	return v
}

func (b *Backend) Handler() http.Handler {
	mux := http.NewServeMux()
	mux.HandleFunc("GET /v1/obj", func(w http.ResponseWriter, r *http.Request) {
		key := r.URL.Query().Get("key")
		if key == "" {
			http.Error(w, "missing key", http.StatusBadRequest)
			return
		}
		n := b.o.DefaultSize
		if s := r.URL.Query().Get("size"); s != "" {
			v, err := strconv.Atoi(s)
			if err != nil || v < 0 || v > 64<<20 {
				http.Error(w, "bad size", http.StatusBadRequest)
				return
			}
			n = v
		}
		b.calls.Add(1)
		if d := b.Delay(key); d > 0 {
			b.o.Sleep(d)
		}
		w.Header().Set("Content-Type", "application/octet-stream")
		_, _ = w.Write(Value(key, n))
	})
	mux.HandleFunc("GET /stats", func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Content-Type", "application/json")
		_ = json.NewEncoder(w).Encode(map[string]int64{"calls": b.Calls()})
	})
	return mux
}
