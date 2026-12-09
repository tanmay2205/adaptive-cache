package policy

import (
	"container/list"
	"time"
)

// queue is a list of keys plus a map from key to its list element, so that
// insert, move and remove are all O(1). FIFO and LRU share it; they differ
// only in what a hit does.
type queue struct {
	l   *list.List
	pos map[string]*list.Element
}

func newQueue() queue {
	return queue{l: list.New(), pos: make(map[string]*list.Element)}
}

// pushBack adds key at the newest end. A key already present is moved there.
func (q *queue) pushBack(key string) {
	if e, ok := q.pos[key]; ok {
		q.l.MoveToBack(e)
		return
	}
	q.pos[key] = q.l.PushBack(key)
}

// front returns the oldest key.
func (q *queue) front() (string, bool) {
	e := q.l.Front()
	if e == nil {
		return "", false
	}
	return e.Value.(string), true
}

// remove deletes key if present.
func (q *queue) remove(key string) {
	if e, ok := q.pos[key]; ok {
		q.l.Remove(e)
		delete(q.pos, key)
	}
}

// FIFO evicts the key that was inserted first. Hits change nothing.
type FIFO struct{ q queue }

// NewFIFO returns an empty FIFO policy.
func NewFIFO() *FIFO { return &FIFO{q: newQueue()} }

// ConcurrentHit does nothing: a FIFO ignores hits.
func (p *FIFO) ConcurrentHit(string, time.Time) {}

func (p *FIFO) OnHit(key string, now time.Time) {}
func (p *FIFO) OnInsert(key string, size int64, cost time.Duration, now time.Time) {
	p.q.pushBack(key)
}
func (p *FIFO) Victim() (string, bool) { return p.q.front() }
func (p *FIFO) OnEvict(key string)     { p.q.remove(key) }
func (p *FIFO) OnDelete(key string)    { p.q.remove(key) }
func (p *FIFO) Name() string           { return "FIFO" }

// LRU evicts the key whose last access is oldest: a hit moves the key to the
// newest end.
type LRU struct{ q queue }

// NewLRU returns an empty LRU policy.
func NewLRU() *LRU { return &LRU{q: newQueue()} }

func (p *LRU) OnHit(key string, now time.Time) {
	if e, ok := p.q.pos[key]; ok {
		p.q.l.MoveToBack(e)
	}
}
func (p *LRU) OnInsert(key string, size int64, cost time.Duration, now time.Time) {
	p.q.pushBack(key)
}
func (p *LRU) Victim() (string, bool) { return p.q.front() }
func (p *LRU) OnEvict(key string)     { p.q.remove(key) }
func (p *LRU) OnDelete(key string)    { p.q.remove(key) }
func (p *LRU) Name() string           { return "LRU" }
