// Package singleflight makes concurrent calls for the same key share one
// execution (blueprint Phase 6 miss path): when many requests miss on the
// same key at once, only the first calls the backend; the others wait for
// its result. Written for this project (D-082); the idea is the same as
// golang.org/x/sync/singleflight.
package singleflight

import "sync"

type call struct {
	done chan struct{} // closed when the leader finishes
	val  []byte
	err  error
	dups int
}

// Group holds the calls in flight, one per key. The zero value is ready.
type Group struct {
	mu sync.Mutex
	m  map[string]*call
}

// Do runs fn for key unless a call for key is already running, in which case
// it waits for that call and returns its result. shared reports whether the
// result went to more than one caller. The key is forgotten as soon as the
// call finishes, so a later Do runs fn again.
func (g *Group) Do(key string, fn func() ([]byte, error)) (val []byte, err error, shared bool) {
	g.mu.Lock()
	if g.m == nil {
		g.m = map[string]*call{}
	}
	if c, ok := g.m[key]; ok {
		c.dups++
		g.mu.Unlock()
		<-c.done
		return c.val, c.err, true
	}
	c := &call{done: make(chan struct{})}
	g.m[key] = c
	g.mu.Unlock()

	func() {
		defer func() { // a panic in fn must not leave waiters blocked forever
			if r := recover(); r != nil {
				c.err = panicError{r}
			}
		}()
		c.val, c.err = fn()
	}()

	g.mu.Lock()
	delete(g.m, key)
	shared = c.dups > 0
	g.mu.Unlock()
	close(c.done)
	return c.val, c.err, shared
}

type panicError struct{ v any }

func (p panicError) Error() string { return "singleflight: function panicked" }
