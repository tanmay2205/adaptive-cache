package store

import (
	"math/rand/v2"
	"time"
)

// sweeper runs until Close. Each tick it sweeps the shards one by one, so it
// never holds more than one shard's lock, and only for SweepSample keys.
func (s *Store) sweeper(every time.Duration) {
	defer close(s.done)
	r := rand.New(rand.NewPCG(uint64(time.Now().UnixNano()), 0x5eed))
	t := time.NewTicker(every)
	defer t.Stop()
	for {
		select {
		case <-s.stop:
			return
		case <-t.C:
			s.sweepOnce(r)
		}
	}
}

// sweepOnce samples up to sweepSample keys in every shard and deletes the
// expired ones. It returns how many it deleted. Expired keys that are not
// sampled stay until a later sweep or a Get finds them (ASSUMPTION, D-074:
// one sample per shard per tick, no repeat when many are expired).
func (s *Store) sweepOnce(r *rand.Rand) int {
	removed := 0
	for _, sh := range s.shards {
		now := s.now()
		sh.mu.Lock()
		for _, k := range sh.sample(s.sweepSample, r) {
			if sh.items[k].expired(now) {
				sh.remove(k)
				sh.pol.OnDelete(k)
				removed++
			}
		}
		sh.mu.Unlock()
	}
	return removed
}

// Close stops the sweeper (if any) and waits for it to finish. It is safe to
// call more than once. The store stays usable after Close, with lazy expiry
// only.
func (s *Store) Close() {
	s.closeOnce.Do(func() {
		if s.stop != nil {
			close(s.stop)
			<-s.done
		}
	})
}
