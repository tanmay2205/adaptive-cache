//go:build !windows

package clock

import "time"

var base = time.Now()

// Nanos is a monotonic reading in nanoseconds.
func Nanos() int64 { return int64(time.Since(base)) }
