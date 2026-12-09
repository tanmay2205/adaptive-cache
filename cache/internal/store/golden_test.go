package store

import (
	"bufio"
	"compress/gzip"
	"fmt"
	"os"
	"path/filepath"
	"strconv"
	"strings"
	"testing"

	"github.com/tanmay2205/adaptive-cache/cache/internal/policy"
)

// Golden test (amendment A4, protocol 11.1 and 16). The files in
// testdata/golden are written by `python -m sim.experiments.golden` from the
// simulator. The store replays each trace with one shard, no TTL and
// object-count capacity, and must give exactly the same hit/miss outcome and
// evicted keys for every request.

type goldenReq struct {
	del bool
	key string
}

type goldenRun struct {
	policy   string
	capacity int64
	want     []string // "H" or "m" followed by evicted keys, per non-DELETE request
}

func readGolden(t *testing.T, path string) (string, []goldenReq, []goldenRun) {
	t.Helper()
	f, err := os.Open(path)
	if err != nil {
		t.Fatal(err)
	}
	defer f.Close()
	zr, err := gzip.NewReader(f)
	if err != nil {
		t.Fatal(err)
	}
	sc := bufio.NewScanner(zr)
	sc.Buffer(make([]byte, 1<<20), 1<<20)
	var name string
	var reqs []goldenReq
	var runs []goldenRun
	ended := false
	for sc.Scan() {
		ln := sc.Text()
		switch {
		case strings.HasPrefix(ln, "trace "):
			name = strings.Fields(ln)[1]
		case strings.HasPrefix(ln, "G "), strings.HasPrefix(ln, "D "):
			reqs = append(reqs, goldenReq{del: ln[0] == 'D', key: ln[2:]})
		case strings.HasPrefix(ln, "run "):
			f := strings.Fields(ln)
			c, err := strconv.ParseInt(f[2], 10, 64)
			if err != nil {
				t.Fatal(err)
			}
			runs = append(runs, goldenRun{policy: f[1], capacity: c})
		case ln == "end":
			ended = true
		default:
			runs[len(runs)-1].want = append(runs[len(runs)-1].want, ln)
		}
	}
	if err := sc.Err(); err != nil || !ended || len(runs) == 0 {
		t.Fatalf("%s: bad file (err %v, end %v, runs %d)", path, err, ended, len(runs))
	}
	return name, reqs, runs
}

// evictRecorder wraps a policy and records the keys the store evicts.
type evictRecorder struct {
	policy.Policy
	evicted *[]string
}

func (r evictRecorder) OnEvict(key string) {
	*r.evicted = append(*r.evicted, key)
	r.Policy.OnEvict(key)
}

func replayGolden(t *testing.T, reqs []goldenReq, run goldenRun) []string {
	var evicted []string
	s, err := New(Options{Shards: 1, Capacity: run.capacity, Mode: CountItems,
		NewPolicy: func(c int64) policy.Policy {
			p, err := policy.New(run.policy, c)
			if err != nil {
				t.Fatal(err)
			}
			return evictRecorder{p, &evicted}
		}})
	if err != nil {
		t.Fatal(err)
	}
	defer s.Close()
	var got []string
	val := []byte("v")
	for _, r := range reqs {
		if r.del {
			s.Delete(r.key)
			continue
		}
		evicted = evicted[:0]
		if _, ok := s.Get(r.key); ok {
			got = append(got, "H")
			continue
		}
		if err := s.Set(r.key, val, 0); err != nil {
			t.Fatal(err)
		}
		got = append(got, strings.Join(append([]string{"m"}, evicted...), " "))
	}
	return got
}

func TestGoldenAgainstSimulator(t *testing.T) {
	files, _ := filepath.Glob(filepath.Join("testdata", "golden", "*.txt.gz"))
	if len(files) == 0 {
		t.Fatal("no golden files; run: python -m sim.experiments.golden")
	}
	cells := 0
	for _, path := range files {
		name, reqs, runs := readGolden(t, path)
		for _, run := range runs {
			t.Run(fmt.Sprintf("%s/%s/cap%d", name, run.policy, run.capacity), func(t *testing.T) {
				got := replayGolden(t, reqs, run)
				if len(got) != len(run.want) {
					t.Fatalf("%d outcomes, want %d", len(got), len(run.want))
				}
				for i := range got {
					if got[i] != run.want[i] {
						t.Fatalf("first difference at counted request %d: got %q, want %q",
							i, got[i], run.want[i])
					}
				}
			})
			cells++
		}
	}
	t.Logf("%d golden cells compared", cells)
}

// The comparison must be able to fail: replaying each policy's expected
// output with a different policy has to differ somewhere.
func TestGoldenDetectsWrongPolicy(t *testing.T) {
	_, reqs, runs := readGolden(t, filepath.Join("testdata", "golden", "g_w1.txt.gz"))
	swap := map[string]string{"FIFO": "LRU", "LRU": "FIFO", "LFU": "S3-FIFO",
		"SIEVE": "S3-FIFO", "S3-FIFO": "SIEVE"}
	for _, run := range runs {
		wrong := run
		wrong.policy = swap[run.policy]
		got := replayGolden(t, reqs, wrong)
		if strings.Join(got, "\n") == strings.Join(run.want, "\n") {
			t.Errorf("%s cap %d: %s output equals %s's expected output",
				run.policy, run.capacity, wrong.policy, run.policy)
		}
	}
}
