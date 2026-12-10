// Package loadgen replays a trace against a cache node and measures it
// (blueprint Phase 6). Three modes:
//
//   - replay: one client sends the requests strictly in trace order, each
//     after the previous one finished. Used for the simulator-vs-server
//     agreement test (protocol 11.2), where order must match the simulator.
//   - open: requests are started on a fixed schedule (Rate per second) by a
//     pool of Workers, whether or not earlier ones have finished. Latency is
//     measured from the time a request was SCHEDULED to start, so time spent
//     waiting for a free worker counts (avoids coordinated omission).
//   - closed: Workers each send a request and wait for it before sending the
//     next, as fast as possible (maximum throughput; hides queueing delay).
//
// The first floor(Warmup * N) requests run normally but are not counted
// (protocol 9). Hits come from the node's X-Cache header; for a SET, HIT
// means the key was already cached (the simulator's rule).
package loadgen

import (
	"bufio"
	"bytes"
	"errors"
	"fmt"
	"io"
	"net/http"
	"net/url"
	"os"
	"runtime"
	"strconv"
	"strings"
	"sync"
	"time"

	"github.com/HdrHistogram/hdrhistogram-go"

	"github.com/tanmay2205/adaptive-cache/cache/internal/clock"
)

// Req is one trace request.
type Req struct {
	Key     string
	Op      byte // 'G' GET, 'S' SET, 'D' DELETE
	Size    int
	Session string // trace session_id, sent as X-Session-Id (telemetry)
}

const traceHeader = "timestamp_ms,session_id,key,op,size_bytes,miss_cost_ms"

// ReadTrace reads a trace in the common CSV format (docs: trace_format.py).
func ReadTrace(path string) ([]Req, error) {
	f, err := os.Open(path)
	if err != nil {
		return nil, err
	}
	defer f.Close()
	return parseTrace(f)
}

func parseTrace(r io.Reader) ([]Req, error) {
	sc := bufio.NewScanner(r)
	sc.Buffer(make([]byte, 1<<20), 1<<20)
	if !sc.Scan() || strings.TrimRight(sc.Text(), "\r") != traceHeader {
		return nil, errors.New("loadgen: trace header missing or wrong")
	}
	var out []Req
	for n := 2; sc.Scan(); n++ {
		f := strings.Split(strings.TrimRight(sc.Text(), "\r"), ",")
		if len(f) != 6 {
			return nil, fmt.Errorf("loadgen: line %d: %d fields", n, len(f))
		}
		size, err := strconv.Atoi(f[4])
		if err != nil || size < 0 {
			return nil, fmt.Errorf("loadgen: line %d: bad size %q", n, f[4])
		}
		var op byte
		switch f[3] {
		case "GET":
			op = 'G'
		case "SET":
			op = 'S'
		case "DELETE":
			op = 'D'
		default:
			return nil, fmt.Errorf("loadgen: line %d: bad op %q", n, f[3])
		}
		out = append(out, Req{Key: f[2], Op: op, Size: size, Session: f[1]})
	}
	return out, sc.Err()
}

// Config of one run.
type Config struct {
	Node    string        // base URL of the node, e.g. http://127.0.0.1:9000
	Mode    string        // "replay", "open" or "closed"
	Rate    float64       // open mode: requests per second
	Workers int           // open/closed: concurrent clients (default 64)
	Warmup  float64       // fraction of requests not counted (default 0.1; 0 counts all)
	Limit   int           // use only the first Limit requests (0 = all)
	Timeout time.Duration // per request (default 10 s)
}

// Result of one run, over counted requests only.
type Result struct {
	Requests, Hits, Errors int64 // GET and SET requests counted
	BytesReq, BytesHit     int64
	Deletes                int64
	Latency                *hdrhistogram.Histogram // microseconds
	Elapsed                time.Duration           // wall time of the counted part
}

func (r Result) HitRatio() float64     { return ratio(r.Hits, r.Requests) }
func (r Result) ByteHitRatio() float64 { return ratio(r.BytesHit, r.BytesReq) }
func (r Result) Throughput() float64 {
	if r.Elapsed <= 0 {
		return 0
	}
	return float64(r.Requests+r.Deletes) / r.Elapsed.Seconds()
}

// Percentile in milliseconds (p in 0..100).
func (r Result) Percentile(p float64) float64 {
	return float64(r.Latency.ValueAtPercentile(p)) / 1000
}

func ratio(a, b int64) float64 {
	if b == 0 {
		return 0
	}
	return float64(a) / float64(b)
}

func newHist() *hdrhistogram.Histogram { return hdrhistogram.New(1, 60_000_000, 3) }

// tally is one worker's counters; merged at the end. Times are clock.Nanos
// readings: time.Now is too coarse on Windows to time one request (D-087).
type tally struct {
	Result
	start, end int64 // first and last counted request (send / finish), 0 = none
}

func newTally() *tally { return &tally{Result: Result{Latency: newHist()}} }

func (t *tally) record(r Req, hit bool, err error, from, done int64) {
	if t.start == 0 || from < t.start {
		t.start = from
	}
	if done > t.end {
		t.end = done
	}
	if err != nil { // a failed request is counted, but its time is not a latency
		t.Errors++
		return
	}
	_ = t.Latency.RecordValue(max(1, (done-from)/1000)) // microseconds
	if r.Op == 'D' {
		t.Deletes++
		return
	}
	t.Requests++
	t.BytesReq += int64(r.Size)
	if hit {
		t.Hits++
		t.BytesHit += int64(r.Size)
	}
}

func merge(ts []*tally) Result {
	all := newTally()
	for _, t := range ts {
		all.Requests += t.Requests
		all.Hits += t.Hits
		all.Errors += t.Errors
		all.BytesReq += t.BytesReq
		all.BytesHit += t.BytesHit
		all.Deletes += t.Deletes
		all.Latency.Merge(t.Latency)
		if t.start != 0 && (all.start == 0 || t.start < all.start) {
			all.start = t.start
		}
		if t.end > all.end {
			all.end = t.end
		}
	}
	if all.start != 0 {
		all.Elapsed = time.Duration(all.end - all.start)
	}
	return all.Result
}

// client sends single requests to the node.
type client struct {
	base string
	http *http.Client
	body []byte // shared zero bytes for SET bodies
}

func newClient(cfg Config) *client {
	return &client{base: strings.TrimRight(cfg.Node, "/"),
		http: &http.Client{Timeout: cfg.Timeout, Transport: &http.Transport{
			MaxIdleConns: cfg.Workers + 8, MaxIdleConnsPerHost: cfg.Workers + 8,
			DisableCompression: true}}}
}

// do sends r and reports whether the node said HIT.
func (c *client) do(r Req) (bool, error) {
	u := c.base + "/v1/kv/" + url.PathEscape(r.Key)
	var req *http.Request
	var err error
	switch r.Op {
	case 'G':
		req, err = http.NewRequest(http.MethodGet, u+"?size="+strconv.Itoa(r.Size), nil)
	case 'S':
		if len(c.body) < r.Size {
			c.body = make([]byte, r.Size)
		}
		req, err = http.NewRequest(http.MethodPut, u, bytes.NewReader(c.body[:r.Size]))
	default:
		req, err = http.NewRequest(http.MethodDelete, u, nil)
	}
	if err != nil {
		return false, err
	}
	if r.Session != "" {
		req.Header.Set("X-Session-Id", r.Session) // telemetry session_id (Unit 7)
	}
	resp, err := c.http.Do(req)
	if err != nil {
		return false, err
	}
	_, _ = io.Copy(io.Discard, resp.Body)
	resp.Body.Close()
	if resp.StatusCode >= 500 || (r.Op != 'D' && resp.StatusCode >= 300) {
		return false, fmt.Errorf("status %d", resp.StatusCode)
	}
	return resp.Header.Get("X-Cache") == "HIT", nil
}

// Run executes the trace against the node.
func Run(cfg Config, trace []Req) (Result, error) {
	if cfg.Workers <= 0 {
		cfg.Workers = 64
	}
	if cfg.Timeout <= 0 {
		cfg.Timeout = 10 * time.Second
	}
	if cfg.Warmup < 0 || cfg.Warmup >= 1 {
		return Result{}, errors.New("loadgen: warmup must be in [0, 1)")
	}
	if cfg.Limit > 0 && cfg.Limit < len(trace) {
		trace = trace[:cfg.Limit]
	}
	boundary := int(cfg.Warmup * float64(len(trace))) // floor
	switch cfg.Mode {
	case "replay":
		return runReplay(cfg, trace, boundary), nil
	case "closed":
		return runPool(cfg, trace, boundary, nil), nil
	case "open":
		if cfg.Rate <= 0 {
			return Result{}, errors.New("loadgen: open mode needs Rate > 0")
		}
		start := clock.Nanos() + int64(50*time.Millisecond)
		interval := float64(time.Second) / cfg.Rate
		sched := func(i int) int64 { return start + int64(float64(i)*interval) }
		return runPool(cfg, trace, boundary, sched), nil
	}
	return Result{}, fmt.Errorf("loadgen: unknown mode %q", cfg.Mode)
}

func runReplay(cfg Config, trace []Req, boundary int) Result {
	cfg.Workers = 1
	c := newClient(cfg)
	t := newTally()
	for i, r := range trace {
		from := clock.Nanos()
		hit, err := c.do(r)
		if i >= boundary {
			t.record(r, hit, err, from, clock.Nanos())
		}
	}
	return merge([]*tally{t})
}

type job struct {
	i    int
	from int64 // scheduled start in clock.Nanos (open) or 0 (closed)
}

// spinWindow is how long before a send time the dispatcher stops sleeping
// and spins on the clock. time.Sleep overshoots by up to about 0.5 ms on
// Windows (D-087), and that overshoot was counted as request latency: about
// 0.35 ms on every open-loop request (D-096).
const spinWindow = int64(2 * time.Millisecond)

// waitUntil returns at clock.Nanos() >= t: sleep for most of the gap, then
// spin. The spin keeps one CPU busy while the dispatcher waits.
func waitUntil(t int64) {
	if d := t - clock.Nanos(); d > spinWindow {
		time.Sleep(time.Duration(d - spinWindow))
	}
	for clock.Nanos() < t {
		runtime.Gosched()
	}
}

// runPool feeds jobs to Workers goroutines. With sched (open loop) a
// dispatcher releases job i at sched(i); latency counts from sched(i).
// Without it (closed loop) workers take the next job as soon as they are free.
func runPool(cfg Config, trace []Req, boundary int, sched func(int) int64) Result {
	jobs := make(chan job, 1<<16)
	tallies := make([]*tally, cfg.Workers)
	var wg sync.WaitGroup
	for w := range tallies {
		tallies[w] = newTally()
		wg.Add(1)
		go func(t *tally) {
			defer wg.Done()
			c := newClient(cfg)
			for j := range jobs {
				from := j.from
				if from == 0 {
					from = clock.Nanos()
				}
				hit, err := c.do(trace[j.i])
				if j.i >= boundary {
					t.record(trace[j.i], hit, err, from, clock.Nanos())
				}
			}
		}(tallies[w])
	}
	for i := range trace {
		j := job{i: i}
		if sched != nil {
			j.from = sched(i)
			waitUntil(j.from)
		}
		jobs <- j
	}
	close(jobs)
	wg.Wait()
	return merge(tallies)
}
