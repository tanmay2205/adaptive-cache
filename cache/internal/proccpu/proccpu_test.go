package proccpu

import (
	"runtime"
	"testing"
	"time"
)

// Burning CPU on one goroutine for 300 ms must add roughly 300 ms of process
// CPU time: at least 150 ms (scheduling slack) and at most wall x NumCPU.
func TestSecondsCountsBusyTime(t *testing.T) {
	before, err := Seconds()
	if err != nil {
		t.Fatal(err)
	}
	start := time.Now()
	x := 0
	for time.Since(start) < 300*time.Millisecond {
		x++
	}
	wall := time.Since(start).Seconds()
	after, err := Seconds()
	if err != nil {
		t.Fatal(err)
	}
	d := after - before
	t.Logf("busy %.3f s wall, %.3f s process CPU (x=%d)", wall, d, x)
	if d < 0.15 || d > wall*float64(runtime.NumCPU())+0.05 {
		t.Fatalf("process CPU %.3f s for %.3f s busy wall time", d, wall)
	}
}

// Sleeping uses almost no CPU.
func TestSecondsIgnoresSleep(t *testing.T) {
	before, _ := Seconds()
	time.Sleep(300 * time.Millisecond)
	after, _ := Seconds()
	if d := after - before; d > 0.1 {
		t.Fatalf("process CPU %.3f s while sleeping 300 ms", d)
	}
}
