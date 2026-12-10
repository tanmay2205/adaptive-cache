// Package proccpu reads the CPU time the operating system has charged to this
// process (user plus kernel), for the node's /metrics. It replaces the Go
// runtime's estimate, which changed 20x with the client's request spacing
// while the OS count did not (D-098).
package proccpu
