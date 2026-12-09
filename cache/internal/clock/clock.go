// Package clock gives a monotonic clock fine enough to time single requests.
//
// On Windows, Go's time.Now (and time.Since) advances in steps of about
// 0.33-0.5 ms on the project machine (measured, D-087), so a 50 us request
// often reads as 0. Nanos uses QueryPerformanceCounter there; elsewhere it
// uses Go's monotonic clock, which is fine-grained.
package clock

// Since returns the nanoseconds elapsed since t0, a value from Nanos.
func Since(t0 int64) int64 { return Nanos() - t0 }
