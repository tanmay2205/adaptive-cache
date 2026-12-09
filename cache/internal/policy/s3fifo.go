package policy

import (
	"container/list"
	"sync/atomic"
	"time"
)

// S3FIFO ports sim/policies/modern.py S3FIFO, which follows the authors'
// libCacheSim S3FIFOv0.c (D-062).
//
// Small FIFO S holds int(0.1 C), main FIFO M holds C - int(0.1 C), and a ghost
// FIFO G of keys only holds int(0.9 C), all in the store's capacity units. A
// hit adds 1 to the key's counter. A new key goes to M if it is in G (and
// leaves G), otherwise to S, with counter 0. To evict: if M holds more than
// its share, or S is empty, evict from M, else from S.
//   - from S: the oldest key moves to M with counter 0 if its counter is >= 2;
//     otherwise it is the victim and enters G. Repeat until a victim is found
//     or S is empty.
//   - from M: the oldest key with counter >= 1 goes to the newest end with
//     counter min(c, 3) - 1; the first key with counter 0 is the victim.
//
// G is trimmed in OnInsert, after the new key's own G entry is removed.
// Victim changes state (keys move to M or G); the store always follows it
// with OnEvict, as the simulator's runner does.
type S3FIFO struct {
	sCap, mCap, gCap int64
	s, m, g          sizedFIFO
	freq             map[string]*atomic.Int32 // hit counter, capped at 3 (D-079)
}

// NewS3FIFO builds an S3-FIFO for a cache of the given capacity. The shares
// use float multiplication and truncation, exactly as Python int(c * 0.1).
func NewS3FIFO(capacity int64) *S3FIFO {
	sCap := int64(float64(capacity) * 0.10)
	return &S3FIFO{sCap: sCap, mCap: capacity - sCap,
		gCap: int64(float64(capacity) * 0.90),
		s:    newSizedFIFO(), m: newSizedFIFO(), g: newSizedFIFO(),
		freq: map[string]*atomic.Int32{}}
}

func (p *S3FIFO) Name() string { return "S3-FIFO" }

func (p *S3FIFO) OnHit(key string, now time.Time) { p.ConcurrentHit(key, now) }

// ConcurrentHit raises the key's counter by 1, up to 3. The simulator's
// counter has no cap, but every decision only asks c >= 1, c >= 2 or
// min(c, 3), so the cap changes nothing and stops hot keys from writing.
func (p *S3FIFO) ConcurrentHit(key string, _ time.Time) {
	c, ok := p.freq[key]
	if !ok {
		return
	}
	for {
		f := c.Load()
		if f >= 3 || c.CompareAndSwap(f, f+1) {
			return
		}
	}
}

func (p *S3FIFO) OnInsert(key string, size int64, _ time.Duration, _ time.Time) {
	if _, ok := p.freq[key]; ok {
		return
	}
	if _, ok := p.g.remove(key); ok {
		p.m.push(key, size)
	} else {
		p.s.push(key, size)
	}
	p.freq[key] = new(atomic.Int32)
	for p.g.used > p.gCap {
		p.g.popFront()
	}
}

func (p *S3FIFO) Victim() (string, bool) {
	for p.s.len() > 0 || p.m.len() > 0 {
		// A size-0 item (empty value in byte mode) can leave S non-empty with
		// s.used 0 and M empty; then S is used (the simulator would fail).
		if (p.m.used > p.mCap || p.s.used == 0) && p.m.len() > 0 {
			return p.victimMain(), true
		}
		if v, ok := p.victimSmall(); ok {
			return v, true
		}
	}
	return "", false
}

func (p *S3FIFO) victimSmall() (string, bool) {
	for p.s.len() > 0 {
		key, size := p.s.front()
		if p.freq[key].Load() >= 2 {
			p.s.remove(key)
			p.m.push(key, size)
			p.freq[key].Store(0)
			continue
		}
		if size <= p.gCap {
			p.g.push(key, size)
		}
		return key, true
	}
	return "", false
}

func (p *S3FIFO) victimMain() string {
	for {
		key, _ := p.m.front()
		f := p.freq[key].Load()
		if f == 0 {
			return key
		}
		p.m.moveToBack(key)
		p.freq[key].Store(min(f, 3) - 1)
	}
}

func (p *S3FIFO) OnEvict(key string) { p.OnDelete(key) }

func (p *S3FIFO) OnDelete(key string) {
	if _, ok := p.freq[key]; !ok {
		return
	}
	if _, ok := p.s.remove(key); !ok {
		p.m.remove(key)
	}
	delete(p.freq, key)
}

// sizedFIFO is a FIFO of keys with sizes and their total.
type sizedFIFO struct {
	l    *list.List // of *sizedEntry, oldest first
	pos  map[string]*list.Element
	used int64
}

type sizedEntry struct {
	key  string
	size int64
}

func newSizedFIFO() sizedFIFO {
	return sizedFIFO{l: list.New(), pos: map[string]*list.Element{}}
}

func (f *sizedFIFO) len() int { return f.l.Len() }

// push adds key at the newest end; a key already present keeps its place and
// takes the new size (as assignment to a Python OrderedDict does).
func (f *sizedFIFO) push(key string, size int64) {
	if e, ok := f.pos[key]; ok {
		en := e.Value.(*sizedEntry)
		f.used += size - en.size
		en.size = size
		return
	}
	f.pos[key] = f.l.PushBack(&sizedEntry{key, size})
	f.used += size
}

func (f *sizedFIFO) front() (string, int64) {
	en := f.l.Front().Value.(*sizedEntry)
	return en.key, en.size
}

func (f *sizedFIFO) remove(key string) (int64, bool) {
	e, ok := f.pos[key]
	if !ok {
		return 0, false
	}
	size := e.Value.(*sizedEntry).size
	f.l.Remove(e)
	delete(f.pos, key)
	f.used -= size
	return size, true
}

func (f *sizedFIFO) popFront() { key, _ := f.front(); f.remove(key) }

func (f *sizedFIFO) moveToBack(key string) { f.l.MoveToBack(f.pos[key]) }
