package learned

import (
	"fmt"
	"math/rand/v2"
	"strings"
	"testing"
	"time"

	"github.com/tanmay2205/adaptive-cache/cache/internal/model"
	"github.com/tanmay2205/adaptive-cache/cache/internal/policy"
	"github.com/tanmay2205/adaptive-cache/cache/internal/store"
)

// recency is an LR model file whose keep score is -ln(1 + since_last):
// with every cached key sampled it evicts the least recently used.
func recency(t *testing.T, k int, switchAt int64) *model.Model {
	t.Helper()
	q := make([]string, len(model.FeatureNames))
	for i, s := range model.FeatureNames {
		q[i] = fmt.Sprintf("%q", s)
	}
	w := strings.Repeat("0,", len(model.FeatureNames)-1) + "0"
	w = "-1" + w[1:]
	f := fmt.Sprintf(`{"format":"adaptive-cache-model/1","type":"lr","label":"l3","config":"lr","K":%d,
"window_W":50,"switch_at":%d,"missing_value":-1.0,"feature_names":[%s],
"lr":{"weights":[%s],"bias":0,"missing_indicator_features":[]}}`, k, switchAt, strings.Join(q, ","), w)
	m, err := model.Parse([]byte(f), model.FeatureNames)
	if err != nil {
		t.Fatal(err)
	}
	return m
}

func trace(n int) []string {
	r := rand.New(rand.NewPCG(7, 7))
	keys := make([]string, n)
	for i := range keys {
		keys[i] = fmt.Sprintf("k%d", int(r.ExpFloat64()*60))
	}
	return keys
}

// replay runs GET-then-SET-on-miss through a store and returns the hit pattern.
func replay(t *testing.T, newPol func(int64) policy.Policy, shards int, keys []string) []bool {
	t.Helper()
	s, err := store.New(store.Options{Shards: shards, Capacity: 40 * int64(shards), NewPolicy: newPol})
	if err != nil {
		t.Fatal(err)
	}
	hits := make([]bool, len(keys))
	for i, k := range keys {
		if _, ok := s.Get(k); ok {
			hits[i] = true
		} else if err := s.Set(k, []byte("1234567"), 0); err != nil {
			t.Fatal(err)
		}
	}
	return hits
}

func TestBeforeSwitchItIsS3FIFO(t *testing.T) {
	keys := trace(5000)
	f, _ := Factory(recency(t, 8, 1<<40), 1)
	a := replay(t, f, 1, keys)
	b := replay(t, func(c int64) policy.Policy { return policy.NewS3FIFO(c) }, 1, keys)
	for i := range a {
		if a[i] != b[i] {
			t.Fatalf("request %d differs from S3-FIFO", i)
		}
	}
}

func TestFullSampleWithRecencyScoreIsLRU(t *testing.T) {
	keys := trace(5000)
	f, _ := Factory(recency(t, 1000, 0), 1)
	a := replay(t, f, 1, keys)
	b := replay(t, func(int64) policy.Policy { return policy.NewLRU() }, 1, keys)
	for i := range a {
		if a[i] != b[i] {
			t.Fatalf("request %d differs from LRU", i)
		}
	}
}

func TestClockIsSharedAndModelStartsAtSwitch(t *testing.T) {
	keys := trace(4000)
	var pols []*Policy
	f, clock := Factory(recency(t, 8, 1000), 3)
	wrap := func(c int64) policy.Policy { p := f(c).(*Policy); pols = append(pols, p); return p }
	replay(t, wrap, 4, keys)
	if clock.Now() != int64(len(keys)) {
		t.Fatalf("clock %d, want one tick per request (%d)", clock.Now(), len(keys))
	}
	decided := 0
	for _, p := range pols {
		if p.Decisions > 0 {
			decided++
			if p.ModelStart < 1000 {
				t.Fatalf("model decided at %d, before switch_at 1000", p.ModelStart)
			}
		}
	}
	if decided == 0 {
		t.Fatal("no shard used the model after switch_at")
	}
}

func TestSizeFeatureUsesStoredBytes(t *testing.T) {
	f, _ := Factory(recency(t, 8, 0), 1)
	var p *Policy
	s, _ := store.New(store.Options{Shards: 1, Capacity: 10,
		NewPolicy: func(c int64) policy.Policy { p = f(c).(*Policy); return p }})
	_ = s.Set("a", []byte("1234567"), 0) // insert: 7 bytes, capacity units 1
	s.Get("a")                           // hit
	row := make([]float64, len(model.FeatureNames))
	p.feats.Row("a", p.clock.Now(), row)
	if row[8] != 7 || row[1] != 2 {
		t.Fatalf("size %v (want 7), count_w1 %v (want 2)", row[8], row[1])
	}
}

// Several goroutines use one store: the shared Clock is touched from all
// shards at once (run with -race; D-116).
func TestConcurrentUseOfSharedClock(t *testing.T) {
	f, clock := Factory(recency(t, 8, 500), 5)
	s, err := store.New(store.Options{Shards: 8, Capacity: 8 * 30, NewPolicy: f})
	if err != nil {
		t.Fatal(err)
	}
	keys := trace(4000)
	done := make(chan struct{})
	for g := 0; g < 8; g++ {
		go func(g int) {
			defer func() { done <- struct{}{} }()
			for i := g; i < len(keys); i += 8 {
				if _, ok := s.Get(keys[i]); !ok {
					_ = s.Set(keys[i], []byte("12345"), 0)
				}
			}
		}(g)
	}
	for g := 0; g < 8; g++ {
		<-done
	}
	if clock.Now() != int64(len(keys)) {
		t.Fatalf("clock %d, want %d", clock.Now(), len(keys))
	}
}

func TestScorerRanksOlderKeyLower(t *testing.T) {
	var _ policy.Scorer = (*Policy)(nil)
	p := New(recency(t, 8, 0), &Clock{}, 10, 1)
	var now time.Time
	p.OnInsert("old", 1, 0, now)
	p.OnInsert("mid", 1, 0, now)
	p.OnInsert("new", 1, 0, now)
	p.OnHit("mid", now)
	so, sm, sn := p.Score("old", now), p.Score("mid", now), p.Score("new", now)
	if !(so < sn && sn < sm) {
		t.Fatalf("scores old %v new %v mid %v: want old < new < mid (recency)", so, sn, sm)
	}
	if v, _ := p.Victim(); v != "old" { // full sample: Victim picks the lowest Score
		t.Fatalf("victim %q, want old", v)
	}
}
