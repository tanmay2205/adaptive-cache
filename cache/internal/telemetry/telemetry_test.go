package telemetry

import (
	"bytes"
	"encoding/csv"
	"sync"
	"testing"
	"time"
)

// blockingWriter blocks every Write until release is closed: a stuck disk.
type blockingWriter struct {
	release chan struct{}
	mu      sync.Mutex
	buf     bytes.Buffer
}

func (w *blockingWriter) Write(p []byte) (int, error) {
	<-w.release
	w.mu.Lock()
	defer w.mu.Unlock()
	return w.buf.Write(p)
}

func TestWritesHeaderAndEvents(t *testing.T) {
	var out bytes.Buffer
	l := New(&out, 16)
	l.Log(Event{TsMs: 5, Node: "n1", Session: "s1", Key: "a,b", Op: "GET", Hit: true,
		LatencyUs: 120, Size: 64, Policy: "LRU"})
	l.Log(Event{TsMs: 6, Node: "n1", Key: "c", Op: "SET", Size: 8, Policy: "LRU", Prefetched: true})
	if err := l.Close(); err != nil {
		t.Fatal(err)
	}
	rows, err := csv.NewReader(&out).ReadAll()
	if err != nil {
		t.Fatal(err)
	}
	want := [][]string{
		{"ts_ms", "node_id", "session_id", "key", "op", "hit", "latency_us", "size", "policy_name", "prefetched"},
		{"5", "n1", "s1", "a,b", "GET", "1", "120", "64", "LRU", "0"},
		{"6", "n1", "", "c", "SET", "0", "0", "8", "LRU", "1"},
	}
	if len(rows) != len(want) {
		t.Fatalf("rows %v", rows)
	}
	for i := range want {
		for j := range want[i] {
			if rows[i][j] != want[i][j] {
				t.Fatalf("row %d col %d: %q, want %q", i, j, rows[i][j], want[i][j])
			}
		}
	}
	if l.Written() != 2 || l.Dropped() != 0 {
		t.Fatalf("written %d dropped %d", l.Written(), l.Dropped())
	}
}

// With the writer stuck, Log must return at once and count drops; nothing
// is lost from the count: written + dropped = logged.
func TestOverloadDropsInsteadOfBlocking(t *testing.T) {
	w := &blockingWriter{release: make(chan struct{})}
	l := New(w, 8)
	const n = 10000
	start := time.Now()
	accepted := 0
	for i := 0; i < n; i++ {
		if l.Log(Event{TsMs: int64(i), Key: "k", Op: "GET"}) {
			accepted++
		}
	}
	took := time.Since(start)
	if took > 200*time.Millisecond {
		t.Fatalf("%d Log calls took %v with a stuck writer: blocking", n, took)
	}
	// Before the stuck write is reached, a few hundred rows fit in the
	// writer's 64 KiB buffer; after that only the 8-slot channel accepts.
	if l.Dropped() < n/2 {
		t.Fatalf("dropped %d of %d with a stuck writer", l.Dropped(), n)
	}
	if int64(accepted)+l.Dropped() != n {
		t.Fatalf("accepted %d + dropped %d != %d", accepted, l.Dropped(), n)
	}
	close(w.release)
	if err := l.Close(); err != nil {
		t.Fatal(err)
	}
	if l.Written()+l.Dropped() != n {
		t.Fatalf("written %d + dropped %d != %d", l.Written(), l.Dropped(), n)
	}
	t.Logf("%d Log calls in %v; accepted %d, dropped %d", n, took, accepted, l.Dropped())
}

func TestConcurrentLogAndLogAfterClose(t *testing.T) {
	var out bytes.Buffer
	l := New(&out, 1024)
	var wg sync.WaitGroup
	for g := 0; g < 8; g++ {
		wg.Add(1)
		go func() {
			defer wg.Done()
			for i := 0; i < 1000; i++ {
				l.Log(Event{Key: "k", Op: "GET"})
			}
		}()
	}
	wg.Wait()
	if err := l.Close(); err != nil {
		t.Fatal(err)
	}
	if l.Written()+l.Dropped() != 8000 {
		t.Fatalf("written %d + dropped %d != 8000", l.Written(), l.Dropped())
	}
	if l.Log(Event{Key: "late"}) {
		t.Fatal("Log after Close accepted an event")
	}
}
