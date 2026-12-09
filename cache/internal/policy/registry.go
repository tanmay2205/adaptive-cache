package policy

import (
	"fmt"
	"sort"
)

// constructors maps a policy name (as Name() returns it, which is also the
// simulator's name) to a constructor that gets the cache's capacity.
var constructors = map[string]func(capacity int64) Policy{
	"FIFO":    func(int64) Policy { return NewFIFO() },
	"LRU":     func(int64) Policy { return NewLRU() },
	"LFU":     func(int64) Policy { return NewLFU() },
	"SIEVE":   func(int64) Policy { return NewSIEVE() },
	"S3-FIFO": func(c int64) Policy { return NewS3FIFO(c) },
}

// New builds the named policy for a cache (or shard) of the given capacity.
func New(name string, capacity int64) (Policy, error) {
	c, ok := constructors[name]
	if !ok {
		return nil, fmt.Errorf("policy: unknown policy %q (known: %v)", name, Names())
	}
	return c(capacity), nil
}

// Names lists the known policies in sorted order.
func Names() []string {
	var n []string
	for k := range constructors {
		n = append(n, k)
	}
	sort.Strings(n)
	return n
}
