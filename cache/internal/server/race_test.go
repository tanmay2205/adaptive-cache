package server

import (
	"net/http"
	"net/http/httptest"
	"sync/atomic"
	"testing"

	"github.com/tanmay2205/adaptive-cache/cache/internal/policy"
	"github.com/tanmay2205/adaptive-cache/cache/internal/store"
)

// slowRig: a node whose backend blocks the first object request until
// release is closed and answers "old"; later requests answer "old" at once.
func slowRig(t *testing.T) (r *rig, started, release chan struct{}) {
	t.Helper()
	started, release = make(chan struct{}), make(chan struct{})
	var n atomic.Int64
	back := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, req *http.Request) {
		if n.Add(1) == 1 {
			close(started)
			<-release
		}
		_, _ = w.Write([]byte("old"))
	}))
	st, _ := store.New(store.Options{Shards: 1, Capacity: 10,
		NewPolicy: func(c int64) policy.Policy { return policy.NewLRU() }})
	srv := New(Options{Store: st, BackendURL: back.URL})
	node := httptest.NewServer(srv)
	t.Cleanup(func() { node.Close(); back.Close(); st.Close() })
	return &rig{srv: srv, node: node, back: back}, started, release
}

// A PUT that lands while a miss for the same key is being fetched must win:
// the fetched (older) value must not overwrite it (D-096 finding 2).
func TestFetchDoesNotOverwriteConcurrentPut(t *testing.T) {
	r, started, release := slowRig(t)
	done := make(chan []byte)
	go func() { _, _, b := r.do(t, "GET", "/v1/kv/k", nil); done <- b }()
	<-started
	r.do(t, "PUT", "/v1/kv/k", []byte("new"))
	close(release)
	if b := <-done; string(b) != "old" { // the GET began before the PUT
		t.Fatalf("in-flight GET got %q", b)
	}
	if _, xc, b := r.do(t, "GET", "/v1/kv/k", nil); string(b) != "new" || xc != "HIT" {
		t.Fatalf("after the fetch: %s %q, want HIT \"new\"", xc, b)
	}
}

// A DELETE that lands while a miss is being fetched must not be undone.
func TestFetchDoesNotUndoConcurrentDelete(t *testing.T) {
	r, started, release := slowRig(t)
	done := make(chan struct{})
	go func() { r.do(t, "GET", "/v1/kv/k", nil); close(done) }()
	<-started
	r.do(t, "DELETE", "/v1/kv/k", nil)
	close(release)
	<-done
	if r.srv.o.Store.Contains("k") {
		t.Fatal("deleted key was stored by the fetch that was in flight")
	}
}
