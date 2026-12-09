package policy

import (
	"container/list"
	"sync/atomic"
	"time"
)

// SIEVE follows [SIEVE] Algorithm 1, as sim/policies/modern.py does.
//
// One queue: the list front is the tail (oldest insert), the back is the head
// (newest insert). A hit sets the key's visited bit and moves nothing. A new
// key goes to the head unvisited. To evict, the hand starts where it stopped
// (the tail if unset) and moves towards the head: a visited key is cleared
// and stays; the first unvisited key is the victim. The hand is left on the
// victim's neighbour towards the head, or unset if there is none.
type SIEVE struct {
	q    *list.List // of *sieveEntry
	pos  map[string]*list.Element
	hand *list.Element // nil = unset
}

type sieveEntry struct {
	key     string
	visited atomic.Bool // atomic: set by ConcurrentHit under a read lock
}

func NewSIEVE() *SIEVE { return &SIEVE{q: list.New(), pos: map[string]*list.Element{}} }

func (p *SIEVE) Name() string { return "SIEVE" }

func (p *SIEVE) OnHit(key string, now time.Time) { p.ConcurrentHit(key, now) }

// ConcurrentHit sets the visited bit (line 2). It writes only when the bit
// is clear, so hot keys do not keep writing the same memory.
func (p *SIEVE) ConcurrentHit(key string, _ time.Time) {
	if e, ok := p.pos[key]; ok {
		if v := &e.Value.(*sieveEntry).visited; !v.Load() {
			v.Store(true)
		}
	}
}

func (p *SIEVE) OnInsert(key string, _ int64, _ time.Duration, _ time.Time) {
	if _, ok := p.pos[key]; ok {
		return
	}
	p.pos[key] = p.q.PushBack(&sieveEntry{key: key}) // lines 15-16
}

func (p *SIEVE) Victim() (string, bool) {
	o := p.hand // lines 5-7
	if o == nil {
		o = p.q.Front()
	}
	if o == nil {
		return "", false
	}
	for o.Value.(*sieveEntry).visited.Load() { // line 8
		o.Value.(*sieveEntry).visited.Store(false) // line 9
		if o = o.Next(); o == nil {                // lines 10-12
			o = p.q.Front()
		}
	}
	p.hand = o.Next() // line 13
	return o.Value.(*sieveEntry).key, true
}

func (p *SIEVE) OnEvict(key string) { p.OnDelete(key) }

// OnDelete removes key. A key that holds the hand passes it on towards the
// head, as line 13 does (D-060; the paper does not cover deletes).
func (p *SIEVE) OnDelete(key string) {
	e, ok := p.pos[key]
	if !ok {
		return
	}
	if p.hand == e {
		p.hand = e.Next()
	}
	p.q.Remove(e)
	delete(p.pos, key)
}
