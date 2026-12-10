//go:build !windows

package proccpu

import "syscall"

// Seconds is the process's user plus system CPU time (getrusage).
func Seconds() (float64, error) {
	var ru syscall.Rusage
	if err := syscall.Getrusage(syscall.RUSAGE_SELF, &ru); err != nil {
		return 0, err
	}
	return float64(ru.Utime.Nano()+ru.Stime.Nano()) * 1e-9, nil
}
