package singleflight

import (
	"errors"
	"sync"
	"sync/atomic"
	"testing"
	"time"
)

func TestConcurrentCallsShareOneExecution(t *testing.T) {
	var g Group
	var runs atomic.Int32
	release := make(chan struct{})
	const n = 50
	var wg sync.WaitGroup
	results := make([]string, n)
	sharedCount := atomic.Int32{}
	for i := 0; i < n; i++ {
		wg.Add(1)
		go func(i int) {
			defer wg.Done()
			v, err, shared := g.Do("k", func() ([]byte, error) {
				runs.Add(1)
				<-release
				return []byte("value"), nil
			})
			if err != nil {
				t.Error(err)
			}
			if shared {
				sharedCount.Add(1)
			}
			results[i] = string(v)
		}(i)
	}
	time.Sleep(50 * time.Millisecond) // let all callers join the first call
	close(release)
	wg.Wait()
	if runs.Load() != 1 {
		t.Fatalf("fn ran %d times, want 1", runs.Load())
	}
	for i, r := range results {
		if r != "value" {
			t.Fatalf("caller %d got %q", i, r)
		}
	}
	if sharedCount.Load() != n {
		t.Fatalf("shared reported by %d of %d callers", sharedCount.Load(), n)
	}
}

func TestDifferentKeysAndLaterCallsRunAgain(t *testing.T) {
	var g Group
	runs := 0
	fn := func() ([]byte, error) { runs++; return nil, nil }
	g.Do("a", fn)
	g.Do("b", fn)
	g.Do("a", fn) // previous "a" finished: runs again
	if runs != 3 {
		t.Fatalf("runs %d", runs)
	}
}

func TestErrorAndPanicReachCallers(t *testing.T) {
	var g Group
	boom := errors.New("boom")
	if _, err, _ := g.Do("e", func() ([]byte, error) { return nil, boom }); !errors.Is(err, boom) {
		t.Fatalf("err %v", err)
	}
	if _, err, _ := g.Do("p", func() ([]byte, error) { panic("x") }); err == nil {
		t.Fatal("panic not turned into an error")
	}
	// the key is free again after a panic
	if v, _, _ := g.Do("p", func() ([]byte, error) { return []byte("ok"), nil }); string(v) != "ok" {
		t.Fatal("key stuck after panic")
	}
}
