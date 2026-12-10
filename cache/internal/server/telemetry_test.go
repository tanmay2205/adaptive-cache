package server

import (
	"bytes"
	"encoding/csv"
	"net/http"
	"net/http/httptest"
	"testing"

	"github.com/tanmay2205/adaptive-cache/cache/internal/backend"
	"github.com/tanmay2205/adaptive-cache/cache/internal/policy"
	"github.com/tanmay2205/adaptive-cache/cache/internal/store"
	"github.com/tanmay2205/adaptive-cache/cache/internal/telemetry"
)

// Each GET, PUT and DELETE gives one event with the trace-format op name,
// the hit flag the client saw, the value size and the X-Session-Id header.
func TestTelemetryEvents(t *testing.T) {
	be := backend.New(backend.Options{})
	back := httptest.NewServer(be.Handler())
	defer back.Close()
	st, err := store.New(store.Options{Shards: 1, Capacity: 10,
		NewPolicy: func(c int64) policy.Policy { return policy.NewLRU() }})
	if err != nil {
		t.Fatal(err)
	}
	defer st.Close()
	var out bytes.Buffer
	tel := telemetry.New(&out, 64)
	srv := New(Options{Store: st, BackendURL: back.URL, Telemetry: tel, NodeID: "n7", Policy: "LRU"})
	node := httptest.NewServer(srv)
	defer node.Close()
	send := func(method, path, session string, body []byte) {
		req, _ := http.NewRequest(method, node.URL+path, bytes.NewReader(body))
		if session != "" {
			req.Header.Set("X-Session-Id", session)
		}
		resp, err := http.DefaultClient.Do(req)
		if err != nil {
			t.Fatal(err)
		}
		resp.Body.Close()
	}
	send("GET", "/v1/kv/a?size=20", "s1", nil) // miss
	send("GET", "/v1/kv/a", "s1", nil)         // hit
	send("PUT", "/v1/kv/b", "", make([]byte, 7))
	send("PUT", "/v1/kv/b", "", make([]byte, 9)) // already cached: HIT
	send("DELETE", "/v1/kv/b", "s2", nil)        // found
	send("DELETE", "/v1/kv/zz", "", nil)         // not found
	m := srv.Snapshot()
	if err := tel.Close(); err != nil {
		t.Fatal(err)
	}
	rows, err := csv.NewReader(&out).ReadAll()
	if err != nil {
		t.Fatal(err)
	}
	// key, op, hit, size, session
	want := [][5]string{{"a", "GET", "0", "20", "s1"}, {"a", "GET", "1", "20", "s1"},
		{"b", "SET", "0", "7", ""}, {"b", "SET", "1", "9", ""},
		{"b", "DELETE", "1", "0", "s2"}, {"zz", "DELETE", "0", "0", ""}}
	if len(rows) != len(want)+1 {
		t.Fatalf("%d rows: %v", len(rows), rows)
	}
	for i, w := range want {
		r := rows[i+1]
		got := [5]string{r[3], r[4], r[5], r[7], r[2]}
		if got != w || r[1] != "n7" || r[8] != "LRU" || r[9] != "0" {
			t.Errorf("row %d: %v, want key/op/hit/size/session %v", i+1, r, w)
		}
	}
	if m.TelemetryDropped != 0 {
		t.Errorf("dropped %d", m.TelemetryDropped)
	}
	if after := srv.Snapshot(); after.TelemetryWritten != 6 {
		t.Errorf("TelemetryWritten %d, want 6", after.TelemetryWritten)
	}
}

type stuckWriter struct{ release chan struct{} }

func (w stuckWriter) Write(p []byte) (int, error) { <-w.release; return len(p), nil }

// Overload at node level: the telemetry file never accepts a byte, yet all
// requests are answered and the extra events are counted as drops.
func TestTelemetryStuckWriterDoesNotBlockRequests(t *testing.T) {
	r := newRig(t, 10, 0, false)
	w := stuckWriter{release: make(chan struct{})}
	tel := telemetry.New(w, 4)
	r.srv.o.Telemetry = tel
	const n = 300
	for i := 0; i < n; i++ {
		if c, _, _ := r.do(t, "GET", "/v1/kv/k?size=8", nil); c != 200 {
			t.Fatalf("request %d: status %d", i, c)
		}
	}
	m := r.srv.Snapshot()
	t.Logf("%d requests answered with a stuck telemetry writer; dropped %d, written %d",
		n, m.TelemetryDropped, m.TelemetryWritten)
	if m.TelemetryDropped == 0 {
		t.Fatal("no drops with a stuck writer and a 4-event buffer")
	}
	close(w.release)
	if err := tel.Close(); err != nil {
		t.Fatal(err)
	}
	if tel.Written()+tel.Dropped() != n {
		t.Fatalf("written %d + dropped %d != %d", tel.Written(), tel.Dropped(), n)
	}
}
