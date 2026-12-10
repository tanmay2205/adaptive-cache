//go:build windows

package proccpu

import "syscall"

// Seconds is the process's user plus kernel CPU time (GetProcessTimes).
func Seconds() (float64, error) {
	h, err := syscall.GetCurrentProcess()
	if err != nil {
		return 0, err
	}
	var creation, exit, kernel, user syscall.Filetime
	if err := syscall.GetProcessTimes(h, &creation, &exit, &kernel, &user); err != nil {
		return 0, err
	}
	// FILETIME durations count 100 ns units. (Filetime.Nanoseconds converts a
	// date to Unix time, so it is not used for durations.)
	ticks := func(f syscall.Filetime) uint64 { return uint64(f.HighDateTime)<<32 | uint64(f.LowDateTime) }
	return float64(ticks(kernel)+ticks(user)) * 100e-9, nil
}
