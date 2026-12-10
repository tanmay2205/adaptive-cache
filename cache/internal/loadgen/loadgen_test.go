package loadgen

import (
	"net/http"
	"net/http/httptest"
	"strings"
	"sync/atomic"
	"testing"
	"time"

	"github.com/tanmay2205/adaptive-cache/cache/internal/backend"
	"github.com/tanmay2205/adaptive-cache/cache/internal/policy"
	"github.com/tanmay2205/adaptive-cache/cache/internal/server"
	"github.com/tanmay2205/adaptive-cache/cache/internal/store"
)

func traceOf(lines ...string) string {
	return traceHeader + "\n" + strings.Join(lines, "\n") + "\n"
}

func TestParseTrace(t *testing.T) {
	tr, err := parseTrace(strings.NewReader(traceOf(
		"0,-,A,GET,10,1.000", "1,-,B,SET,20,1.000", "2,-,A,DELETE,0,1.000")))
	if err != nil || len(tr) != 3 || tr[0] != (Req{"A", 'G', 10, "-"}) || tr[1].Op != 'S' || tr[2].Op != 'D' {
		t.Fatalf("got %v %v", tr, err)
	}
	for _, bad := range []string{"nope\n", traceOf("0,-,A,PUT,1,1"), traceOf("0,-,A,GET,x,1"), traceOf("0,A,GET,1,1")} {
		if _, err := parseTrace(strings.NewReader(bad)); err == nil {
			t.Errorf("accepted %q", bad)
		}
	}
}

// node starts an in-process node (1 shard, given policy and capacity) with a
// zero-delay backend.
func node(t *testing.T, pol string, capacity int64) string {
	t.Helper()
	be := httptest.NewServer(backend.New(backend.Options{Delays: []time.Duration{0}}).Handler())
	st, _ := store.New(store.Options{Shards: 1, Capacity: capacity,
		NewPolicy: func(c int64) policy.Policy { p, _ := policy.New(pol, c); return p }})
	nd := httptest.NewServer(server.New(server.Options{Store: st, BackendURL: be.URL}))
	t.Cleanup(func() { nd.Close(); be.Close(); st.Close() })
	return nd.URL
}

func keys(s string, op byte) []Req {
	var out []Req
	for _, k := range strings.Fields(s) {
		out = append(out, Req{Key: k, Op: op, Size: 10})
	}
	return out
}

func TestReplayCountsLikeTheSimulator(t *testing.T) {
	// LRU cap 2, "A B A C A": m m H m H (sim/tests/test_classic.py)
	res, err := Run(Config{Node: node(t, "LRU", 2), Mode: "replay"}, keys("A B A C A", 'G'))
	if err != nil || res.Requests != 5 || res.Hits != 2 || res.Errors != 0 {
		t.Fatalf("%+v %v", res, err)
	}
	// SET of a cached key is a hit, of a new key a miss; DELETE is not counted.
	tr := []Req{{Key: "A", Op: 'S', Size: 5}, {Key: "A", Op: 'S', Size: 5}, {Key: "A", Op: 'D'}, {Key: "A", Op: 'G', Size: 5}}
	res, _ = Run(Config{Node: node(t, "LRU", 2), Mode: "replay"}, tr)
	if res.Requests != 3 || res.Hits != 1 || res.Deletes != 1 || res.BytesReq != 15 || res.BytesHit != 5 {
		t.Fatalf("SET/DELETE counting: %+v", res)
	}
}

func TestWarmupBoundary(t *testing.T) {
	// 10 requests, warm-up 0.25 -> floor(2.5) = 2 not counted
	res, _ := Run(Config{Node: node(t, "LRU", 10), Mode: "replay", Warmup: 0.25},
		keys("A A A A A A A A A A", 'G'))
	if res.Requests != 8 || res.Hits != 8 {
		t.Fatalf("counted %d hits %d", res.Requests, res.Hits)
	}
}

func TestClosedAndOpenComplete(t *testing.T) {
	tr := keys(strings.Repeat("A B C D E F G H ", 50), 'G')
	for _, cfg := range []Config{{Mode: "closed", Workers: 8}, {Mode: "open", Workers: 8, Rate: 4000}} {
		cfg.Node = node(t, "SIEVE", 100)
		res, err := Run(cfg, tr)
		if err != nil || res.Requests != 400 || res.Errors != 0 || res.Latency.TotalCount() != 400 {
			t.Fatalf("%s: %+v %v", cfg.Mode, res, err)
		}
		if res.Hits < 380 { // 8 keys, cache 100: only the first misses
			t.Errorf("%s: %d hits", cfg.Mode, res.Hits)
		}
	}
	if _, err := Run(Config{Mode: "open"}, tr); err == nil {
		t.Error("open mode without a rate accepted")
	}
}

// Why open loop: the node stalls once for 300 ms. A closed-loop client waits
// and sends nothing meanwhile, so only one request looks slow. An open-loop
// client keeps its schedule, so every request due during the stall waits too,
// and the latency it records shows the queue (coordinated omission avoided).
func TestOpenLoopSeesTheStallClosedLoopHides(t *testing.T) {
	var n atomic.Int64
	stall := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if n.Add(1) == 200 {
			time.Sleep(300 * time.Millisecond)
		}
		w.Header().Set("X-Cache", "HIT")
	}))
	defer stall.Close()
	tr := keys(strings.Repeat("k ", 2000), 'G')
	closed, _ := Run(Config{Node: stall.URL, Mode: "closed", Workers: 1}, tr)
	n.Store(0)
	open, _ := Run(Config{Node: stall.URL, Mode: "open", Workers: 1, Rate: 1000}, tr)
	t.Logf("p95: closed %.2f ms, open %.2f ms; max: closed %.1f, open %.1f",
		closed.Percentile(95), open.Percentile(95), closed.Percentile(100), open.Percentile(100))
	if closed.Percentile(95) > 50 {
		t.Errorf("closed loop p95 %.1f ms; expected the stall to show in one request only", closed.Percentile(95))
	}
	if open.Percentile(95) < 50 {
		t.Errorf("open loop p95 %.1f ms; expected the queue behind the stall to show", open.Percentile(95))
	}
}
