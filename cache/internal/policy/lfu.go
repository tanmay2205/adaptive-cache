package policy

import (
	"container/list"
	"time"
)

// LFU evicts a key with the lowest access count; ties go to the least
// recently used of them (amendment A4). Counts live only while a key is
// cached and start at 1 on insert (D-055), as in sim/policies/classic.py.
//
// O(1) per operation: a list of frequency nodes in increasing order, each
// holding its keys oldest-first. A hit moves a key to the node for count+1
// (created right after its node if missing), so the victim is always the
// first key of the first node.
type LFU struct {
	nodes *list.List // of *lfuNode, lowest count first
	where map[string]lfuPos
}

type lfuNode struct {
	count int
	keys  *list.List // of string; front = least recently entered
}

type lfuPos struct {
	node *list.Element // its *lfuNode
	elem *list.Element // its key inside node.keys
}

func NewLFU() *LFU { return &LFU{nodes: list.New(), where: map[string]lfuPos{}} }

func (p *LFU) Name() string { return "LFU" }

func (p *LFU) OnInsert(key string, _ int64, _ time.Duration, _ time.Time) {
	if _, ok := p.where[key]; ok {
		return
	}
	first := p.nodes.Front()
	if first == nil || first.Value.(*lfuNode).count != 1 {
		first = p.nodes.PushFront(&lfuNode{count: 1, keys: list.New()})
	}
	p.where[key] = lfuPos{first, first.Value.(*lfuNode).keys.PushBack(key)}
}

func (p *LFU) OnHit(key string, _ time.Time) {
	pos, ok := p.where[key]
	if !ok {
		return
	}
	n := pos.node.Value.(*lfuNode)
	next := pos.node.Next()
	if next == nil || next.Value.(*lfuNode).count != n.count+1 {
		next = p.nodes.InsertAfter(&lfuNode{count: n.count + 1, keys: list.New()}, pos.node)
	}
	p.unlink(pos)
	p.where[key] = lfuPos{next, next.Value.(*lfuNode).keys.PushBack(key)}
}

func (p *LFU) Victim() (string, bool) {
	first := p.nodes.Front()
	if first == nil {
		return "", false
	}
	return first.Value.(*lfuNode).keys.Front().Value.(string), true
}

func (p *LFU) OnEvict(key string) { p.OnDelete(key) }

func (p *LFU) OnDelete(key string) {
	if pos, ok := p.where[key]; ok {
		p.unlink(pos)
		delete(p.where, key)
	}
}

// unlink takes a key out of its node and drops the node if it is now empty.
func (p *LFU) unlink(pos lfuPos) {
	n := pos.node.Value.(*lfuNode)
	n.keys.Remove(pos.elem)
	if n.keys.Len() == 0 {
		p.nodes.Remove(pos.node)
	}
}
