package clock

import (
	"testing"
	"time"
)

// The clock must resolve microseconds: short gaps must not read as zero.
func TestResolution(t *testing.T) {
	zeros, minStep := 0, int64(1<<62)
	for i := 0; i < 20000; i++ {
		t0 := Nanos()
		for j := 0; j < 200; j++ {
			_ = j * j
		}
		d := Since(t0)
		if d <= 0 {
			zeros++
		} else if d < minStep {
			minStep = d
		}
	}
	t.Logf("min non-zero step %d ns, zero readings %d of 20000", minStep, zeros)
	if zeros > 200 || minStep > 10_000 {
		t.Fatalf("clock too coarse: min step %d ns, %d zero readings", minStep, zeros)
	}
}

func TestAgreesWithWallClock(t *testing.T) {
	t0, w0 := Nanos(), time.Now()
	time.Sleep(100 * time.Millisecond)
	d, w := Since(t0), time.Since(w0)
	if diff := d - int64(w); diff < -int64(2*time.Millisecond) || diff > int64(2*time.Millisecond) {
		t.Fatalf("clock %d ns vs time.Since %v", d, w)
	}
}
