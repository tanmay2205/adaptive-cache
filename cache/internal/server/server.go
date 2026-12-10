// Package server is the cache node's HTTP layer (blueprint Phase 6).
//
//	GET    /v1/kv/{key}[?size=N]  value; a miss is read through from the
//	                              backend (one backend call per key at a time,
//	                              singleflight) and stored
//	PUT    /v1/kv/{key}           store the request body
//	DELETE /v1/kv/{key}           remove the key
//	GET    /metrics               counters and process figures as JSON
//	POST   /admin/reset           zero the request counters (warm-up boundary)
//
// With Options.Telemetry set, every GET, PUT and DELETE also hands one event
// to the non-blocking logger (blueprint Phase 7); a request never waits for
// it. The client may name its session in the X-Session-Id header.
// GET and PUT responses carry X-Cache: HIT or MISS. For PUT, HIT means the key
// was already cached, which is how the simulator counts a SET (D-085).
package server

import (
	"encoding/json"
	"fmt"
	"io"
	"net/http"
	"net/url"
	"runtime"
	"runtime/metrics"
	"strconv"
	"sync"
	"sync/atomic"
	"time"

	"github.com/tanmay2205/adaptive-cache/cache/internal/clock"
	"github.com/tanmay2205/adaptive-cache/cache/internal/proccpu"
	"github.com/tanmay2205/adaptive-cache/cache/internal/singleflight"
	"github.com/tanmay2205/adaptive-cache/cache/internal/store"
	"github.com/tanmay2205/adaptive-cache/cache/internal/telemetry"
)

// Options configures a Server.
type Options struct {
	Store       *store.Store
	BackendURL  string       // e.g. http://127.0.0.1:9001
	Client      *http.Client // default: keep-alive client with a 10 s timeout
	NoSingle    bool         // turn singleflight off (stampede comparison, E8)
	Description map[string]any
	MaxBody     int64 // PUT body limit; default 64 MiB

	Telemetry *telemetry.Logger // nil: no events (Unit 7)
	NodeID    string            // node_id column of telemetry events
	Policy    string            // policy_name column of telemetry events
}

// Server is an http.Handler.
type Server struct {
	o     Options
	sf    singleflight.Group
	mux   *http.ServeMux
	start time.Time

	writes [64]writeStripe // ordering of fetch-store against PUT/DELETE (D-097)

	gets, hits, misses, sets, setHits, deletes atomic.Int64
	backendCalls, backendErrors, shared        atomic.Int64
}

// writeStripe tracks backend fetches in flight for the keys that hash to it.
// A PUT or DELETE of a key marks its in-flight fetch dirty; a dirty fetch
// does not store its (older) value. The stripe lock is held around the
// mark-and-write and the check-and-store, so neither can slip between the
// other's two steps. Lock order: stripe, then store shard.
type writeStripe struct {
	mu sync.Mutex
	m  map[string]*fetchState
}

type fetchState struct {
	n     int  // fetches of this key in flight (more than 1 only with NoSingle)
	dirty bool // a PUT or DELETE happened since the first of them started
}

func (s *Server) stripe(key string) *writeStripe {
	h := uint32(2166136261) // FNV-1a 32
	for i := 0; i < len(key); i++ {
		h ^= uint32(key[i])
		h *= 16777619
	}
	return &s.writes[h%uint32(len(s.writes))]
}

// beginFetch registers a fetch of key; endFetch removes it.
func (s *Server) beginFetch(key string) *fetchState {
	st := s.stripe(key)
	st.mu.Lock()
	defer st.mu.Unlock()
	if st.m == nil {
		st.m = map[string]*fetchState{}
	}
	f := st.m[key]
	if f == nil {
		f = &fetchState{}
		st.m[key] = f
	}
	f.n++
	return f
}

func (s *Server) endFetch(key string) {
	st := s.stripe(key)
	st.mu.Lock()
	defer st.mu.Unlock()
	if f := st.m[key]; f != nil {
		if f.n--; f.n == 0 {
			delete(st.m, key)
		}
	}
}

// write runs a PUT or DELETE of key: marks any in-flight fetch dirty and
// applies op, under the stripe lock.
func (s *Server) write(key string, op func()) {
	st := s.stripe(key)
	st.mu.Lock()
	defer st.mu.Unlock()
	if f := st.m[key]; f != nil {
		f.dirty = true
	}
	op()
}

func New(o Options) *Server {
	if o.Client == nil {
		o.Client = &http.Client{Timeout: 10 * time.Second, Transport: &http.Transport{
			MaxIdleConns: 1024, MaxIdleConnsPerHost: 1024, IdleConnTimeout: 90 * time.Second}}
	}
	if o.MaxBody <= 0 {
		o.MaxBody = 64 << 20
	}
	s := &Server{o: o, mux: http.NewServeMux(), start: time.Now()}
	s.mux.HandleFunc("GET /v1/kv/{key}", s.get)
	s.mux.HandleFunc("PUT /v1/kv/{key}", s.put)
	s.mux.HandleFunc("DELETE /v1/kv/{key}", s.del)
	s.mux.HandleFunc("GET /metrics", s.metrics)
	s.mux.HandleFunc("POST /admin/reset", s.reset)
	return s
}

func (s *Server) ServeHTTP(w http.ResponseWriter, r *http.Request) { s.mux.ServeHTTP(w, r) }

func (s *Server) get(w http.ResponseWriter, r *http.Request) {
	key := r.PathValue("key")
	t0 := clock.Nanos()
	s.gets.Add(1)
	if v, ok := s.o.Store.Get(key); ok {
		s.hits.Add(1)
		writeValue(w, "HIT", v)
		s.event(r, t0, key, "GET", true, len(v))
		return
	}
	s.misses.Add(1)
	size := r.URL.Query().Get("size")
	fetch := func() ([]byte, error) { return s.fetch(key, size) }
	var v []byte
	var err error
	if s.o.NoSingle {
		v, err = fetch()
	} else {
		var sh bool
		v, err, sh = s.sf.Do(key, fetch)
		if sh {
			s.shared.Add(1)
		}
	}
	if err != nil {
		http.Error(w, err.Error(), http.StatusBadGateway)
		s.event(r, t0, key, "GET", false, 0)
		return
	}
	writeValue(w, "MISS", v)
	s.event(r, t0, key, "GET", false, len(v))
}

// event logs one request if telemetry is on. latency_us is the node's own
// handling time (arrival to response written).
func (s *Server) event(r *http.Request, t0 int64, key, op string, hit bool, size int) {
	if s.o.Telemetry == nil {
		return
	}
	s.o.Telemetry.Log(telemetry.Event{TsMs: time.Now().UnixMilli(), Node: s.o.NodeID,
		Session: r.Header.Get("X-Session-Id"), Key: key, Op: op, Hit: hit,
		LatencyUs: (clock.Nanos() - t0) / 1000, Size: int64(size), Policy: s.o.Policy})
}

// fetch reads key from the backend and stores it. It runs once per key at a
// time under singleflight; the store keeps its own copy of the value.
func (s *Server) fetch(key, size string) ([]byte, error) {
	s.backendCalls.Add(1)
	f := s.beginFetch(key)
	defer s.endFetch(key)
	u := s.o.BackendURL + "/v1/obj?key=" + url.QueryEscape(key)
	if size != "" {
		u += "&size=" + url.QueryEscape(size)
	}
	resp, err := s.o.Client.Get(u)
	if err != nil {
		s.backendErrors.Add(1)
		return nil, fmt.Errorf("backend: %w", err)
	}
	defer resp.Body.Close()
	v, err := io.ReadAll(resp.Body)
	if err != nil || resp.StatusCode != http.StatusOK {
		s.backendErrors.Add(1)
		return nil, fmt.Errorf("backend: status %d, %v", resp.StatusCode, err)
	}
	// Store only if no PUT or DELETE of key happened during the fetch: a
	// newer write must not be overwritten (or a delete undone) by this older
	// value (D-096, D-097). The value is still returned to the waiting GETs,
	// which started before that write. Too large for its shard: served only.
	st := s.stripe(key)
	st.mu.Lock()
	if !f.dirty {
		_ = s.o.Store.Set(key, v, 0)
	}
	st.mu.Unlock()
	return v, nil
}

func (s *Server) put(w http.ResponseWriter, r *http.Request) {
	key := r.PathValue("key")
	t0 := clock.Nanos()
	v, err := io.ReadAll(http.MaxBytesReader(w, r.Body, s.o.MaxBody))
	if err != nil {
		http.Error(w, "body too large or unreadable", http.StatusRequestEntityTooLarge)
		return
	}
	ttl := time.Duration(0)
	if t := r.URL.Query().Get("ttl"); t != "" {
		if ttl, err = time.ParseDuration(t); err != nil {
			http.Error(w, "bad ttl", http.StatusBadRequest)
			return
		}
	}
	s.sets.Add(1)
	state := "MISS"
	var setErr error
	s.write(key, func() {
		if s.o.Store.Contains(key) { // HIT = already cached (simulator rule)
			state = "HIT"
			s.setHits.Add(1)
		}
		setErr = s.o.Store.Set(key, v, ttl)
	})
	if setErr != nil {
		http.Error(w, setErr.Error(), http.StatusRequestEntityTooLarge)
		return
	}
	w.Header().Set("X-Cache", state)
	w.WriteHeader(http.StatusNoContent)
	s.event(r, t0, key, "SET", state == "HIT", len(v))
}

func (s *Server) del(w http.ResponseWriter, r *http.Request) {
	t0 := clock.Nanos()
	s.deletes.Add(1)
	key, found := r.PathValue("key"), false
	s.write(key, func() { found = s.o.Store.Delete(key) })
	s.event(r, t0, key, "DELETE", found, 0)
	if found {
		w.WriteHeader(http.StatusNoContent)
		return
	}
	w.WriteHeader(http.StatusNotFound)
}

func (s *Server) reset(w http.ResponseWriter, r *http.Request) {
	for _, c := range []*atomic.Int64{&s.gets, &s.hits, &s.misses, &s.sets, &s.setHits,
		&s.deletes, &s.backendCalls, &s.backendErrors, &s.shared} {
		c.Store(0)
	}
	w.WriteHeader(http.StatusNoContent)
}

// Metrics is the /metrics document.
type Metrics struct {
	Gets, Hits, Misses, Sets, SetHits, Deletes int64
	BackendCalls, BackendErrors, SharedMisses  int64
	Evictions, Items, Used                     int64
	HitRatio                                   float64 // hits / gets since the last reset
	CPUSeconds                                 float64 // OS count of this process's CPU time, user + kernel (D-098)
	RuntimeCPUSeconds                          float64 // Go runtime estimate (total minus idle); not valid as a CPU measure (D-098)
	HeapBytes, Goroutines                      int64
	TelemetryWritten, TelemetryDropped         int64 // events; both 0 with telemetry off
	UptimeSeconds                              float64
	Config                                     map[string]any
}

func (s *Server) Snapshot() Metrics {
	m := Metrics{Gets: s.gets.Load(), Hits: s.hits.Load(), Misses: s.misses.Load(),
		Sets: s.sets.Load(), SetHits: s.setHits.Load(), Deletes: s.deletes.Load(),
		BackendCalls: s.backendCalls.Load(), BackendErrors: s.backendErrors.Load(),
		SharedMisses: s.shared.Load(), Evictions: s.o.Store.Evictions(),
		Items: int64(s.o.Store.Len()), Used: s.o.Store.Used(),
		Goroutines: int64(runtime.NumGoroutine()), UptimeSeconds: time.Since(s.start).Seconds(),
		Config: s.o.Description}
	if s.o.Telemetry != nil {
		m.TelemetryWritten, m.TelemetryDropped = s.o.Telemetry.Written(), s.o.Telemetry.Dropped()
	}
	if m.Gets > 0 {
		m.HitRatio = float64(m.Hits) / float64(m.Gets)
	}
	// RuntimeCPUSeconds: "total" is CPU time available to the process (GOMAXPROCS x wall time),
	// idle included, so busy time is total minus idle (D-087).
	sample := []metrics.Sample{{Name: "/cpu/classes/total:cpu-seconds"},
		{Name: "/cpu/classes/idle:cpu-seconds"}, {Name: "/memory/classes/heap/objects:bytes"}}
	metrics.Read(sample)
	if sample[0].Value.Kind() == metrics.KindFloat64 && sample[1].Value.Kind() == metrics.KindFloat64 {
		m.RuntimeCPUSeconds = sample[0].Value.Float64() - sample[1].Value.Float64()
	}
	if c, err := proccpu.Seconds(); err == nil {
		m.CPUSeconds = c
	}
	if sample[2].Value.Kind() == metrics.KindUint64 {
		m.HeapBytes = int64(sample[2].Value.Uint64())
	}
	return m
}

func (s *Server) metrics(w http.ResponseWriter, r *http.Request) {
	w.Header().Set("Content-Type", "application/json")
	_ = json.NewEncoder(w).Encode(s.Snapshot())
}

func writeValue(w http.ResponseWriter, state string, v []byte) {
	w.Header().Set("X-Cache", state)
	w.Header().Set("Content-Type", "application/octet-stream")
	w.Header().Set("Content-Length", strconv.Itoa(len(v)))
	_, _ = w.Write(v)
}
