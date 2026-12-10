package server

import (
	"bytes"
	"io"
	"net/http"
	"net/http/httptest"
	"strings"
	"sync"
	"testing"
	"time"

	"github.com/tanmay2205/adaptive-cache/cache/internal/backend"
	"github.com/tanmay2205/adaptive-cache/cache/internal/policy"
	"github.com/tanmay2205/adaptive-cache/cache/internal/store"
)

type rig struct {
	be   *backend.Backend
	srv  *Server
	node *httptest.Server
	back *httptest.Server
}

func newRig(t *testing.T, capacity int64, delay time.Duration, noSingle bool) *rig {
	t.Helper()
	be := backend.New(backend.Options{Delays: []time.Duration{delay}})
	back := httptest.NewServer(be.Handler())
	st, err := store.New(store.Options{Shards: 1, Capacity: capacity,
		NewPolicy: func(c int64) policy.Policy { return policy.NewLRU() }})
	if err != nil {
		t.Fatal(err)
	}
	srv := New(Options{Store: st, BackendURL: back.URL, NoSingle: noSingle})
	node := httptest.NewServer(srv)
	t.Cleanup(func() { node.Close(); back.Close(); st.Close() })
	return &rig{be, srv, node, back}
}

func (r *rig) do(t *testing.T, method, path string, body []byte) (int, string, []byte) {
	t.Helper()
	req, _ := http.NewRequest(method, r.node.URL+path, bytes.NewReader(body))
	resp, err := http.DefaultClient.Do(req)
	if err != nil {
		t.Fatal(err)
	}
	defer resp.Body.Close()
	b, _ := io.ReadAll(resp.Body)
	return resp.StatusCode, resp.Header.Get("X-Cache"), b
}

func TestReadThroughHitAndMetrics(t *testing.T) {
	r := newRig(t, 10, 0, false)
	c, state, v := r.do(t, "GET", "/v1/kv/user%3A1?size=20", nil)
	if c != 200 || state != "MISS" || !bytes.Equal(v, backend.Value("user:1", 20)) {
		t.Fatalf("first GET: %d %s %q", c, state, v)
	}
	c, state, v = r.do(t, "GET", "/v1/kv/user%3A1", nil)
	if c != 200 || state != "HIT" || len(v) != 20 {
		t.Fatalf("second GET: %d %s len %d", c, state, len(v))
	}
	m := r.srv.Snapshot()
	if m.Gets != 2 || m.Hits != 1 || m.Misses != 1 || m.BackendCalls != 1 || m.HitRatio != 0.5 {
		t.Fatalf("metrics %+v", m)
	}
	if c, _, _ := r.do(t, "POST", "/admin/reset", nil); c != 204 || r.srv.Snapshot().Gets != 0 {
		t.Fatal("reset did not zero counters")
	}
	if c, _, body := r.do(t, "GET", "/metrics", nil); c != 200 || !strings.Contains(string(body), `"Items":1`) {
		t.Fatalf("metrics endpoint: %d %s", c, body)
	}
}

func TestPutDeleteAndEvictions(t *testing.T) {
	r := newRig(t, 2, 0, false)
	if _, state, _ := r.do(t, "PUT", "/v1/kv/a", []byte("x")); state != "MISS" {
		t.Fatalf("PUT new key: %s", state)
	}
	if _, state, _ := r.do(t, "PUT", "/v1/kv/a", []byte("y")); state != "HIT" {
		t.Fatalf("PUT cached key: %s", state)
	}
	if _, _, v := r.do(t, "GET", "/v1/kv/a", nil); string(v) != "y" {
		t.Fatalf("GET after PUT: %q", v)
	}
	r.do(t, "PUT", "/v1/kv/b", []byte("1"))
	r.do(t, "PUT", "/v1/kv/c", []byte("1")) // capacity 2, LRU: evicts a
	if m := r.srv.Snapshot(); m.Evictions != 1 || m.Items != 2 {
		t.Fatalf("evictions %d items %d", m.Evictions, m.Items)
	}
	if c, _, _ := r.do(t, "DELETE", "/v1/kv/b", nil); c != 204 {
		t.Fatalf("DELETE cached: %d", c)
	}
	if c, _, _ := r.do(t, "DELETE", "/v1/kv/b", nil); c != 404 {
		t.Fatalf("DELETE again: %d", c)
	}
	if c, _, _ := r.do(t, "PUT", "/v1/kv/t?ttl=bad", []byte("1")); c != 400 {
		t.Fatalf("bad ttl: %d", c)
	}
}

func TestBackendDownGives502(t *testing.T) {
	r := newRig(t, 10, 0, false)
	r.back.Close()
	if c, _, _ := r.do(t, "GET", "/v1/kv/k", nil); c != 502 {
		t.Fatalf("status %d", c)
	}
	if r.srv.Snapshot().BackendErrors != 1 {
		t.Fatal("backend error not counted")
	}
}

// stampede sends n concurrent GETs for one cold key to a backend that takes
// 200 ms, and returns the number of backend calls.
func stampede(t *testing.T, noSingle bool, n int) int64 {
	r := newRig(t, 100, 200*time.Millisecond, noSingle)
	var wg sync.WaitGroup
	start := make(chan struct{})
	for i := 0; i < n; i++ {
		wg.Add(1)
		go func() {
			defer wg.Done()
			<-start
			resp, err := http.Get(r.node.URL + "/v1/kv/hot?size=10")
			if err != nil {
				t.Error(err)
				return
			}
			v, _ := io.ReadAll(resp.Body)
			resp.Body.Close()
			if !bytes.Equal(v, backend.Value("hot", 10)) {
				t.Errorf("wrong value %q", v)
			}
		}()
	}
	close(start)
	wg.Wait()
	return r.be.Calls()
}

// Blueprint Phase 6 exit: backend calls collapse from N to 1 per key.
func TestStampedeSingleflight(t *testing.T) {
	const n = 50
	with := stampede(t, false, n)
	without := stampede(t, true, n)
	t.Logf("%d concurrent misses on one key: backend calls %d with singleflight, %d without", n, with, without)
	if with != 1 {
		t.Errorf("with singleflight: %d backend calls, want 1", with)
	}
	if without < n/2 {
		t.Errorf("without singleflight only %d calls; the test is not creating a stampede", without)
	}
}

// /metrics CPUSeconds is the OS count of this process's CPU time (D-098):
// busy work in the process must raise it by roughly the busy time.
func TestSnapshotCPUSecondsIsProcessCPU(t *testing.T) {
	s := newRig(t, 10, 0, false).srv
	before := s.Snapshot().CPUSeconds
	start := time.Now()
	for time.Since(start) < 200*time.Millisecond {
	}
	d := s.Snapshot().CPUSeconds - before
	if d < 0.1 {
		t.Fatalf("CPUSeconds rose %.3f s over 200 ms of busy work", d)
	}
}
