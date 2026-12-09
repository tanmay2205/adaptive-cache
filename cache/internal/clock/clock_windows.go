//go:build windows

package clock

import (
	"syscall"
	"unsafe"
)

var (
	kernel32 = syscall.NewLazyDLL("kernel32.dll")
	qpc      = kernel32.NewProc("QueryPerformanceCounter")
	qpf      = kernel32.NewProc("QueryPerformanceFrequency")
	freq     int64
)

func init() {
	if r, _, err := qpf.Call(uintptr(unsafe.Pointer(&freq))); r == 0 || freq <= 0 {
		panic("clock: QueryPerformanceFrequency failed: " + err.Error())
	}
}

// Nanos is a monotonic reading in nanoseconds (QueryPerformanceCounter).
func Nanos() int64 {
	var c int64
	qpc.Call(uintptr(unsafe.Pointer(&c)))
	// split to avoid overflow of c * 1e9
	return (c/freq)*1_000_000_000 + (c%freq)*1_000_000_000/freq
}
