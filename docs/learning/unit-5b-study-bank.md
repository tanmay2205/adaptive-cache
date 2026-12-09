# Unit 5B study bank

STUDY BANK (written by Claude, not the owner's answers). Check questions with model answers for revision. They are not a record of the owner's understanding and not an exam pass (A9 d). Background: docs/bottleneck-5b.md, docs/checkpoints/phase-5b.md.

**Q1. How does the Go LFU find a victim in O(1)?**
It keeps a list of count nodes in increasing order; each node holds the keys with that count, oldest first. A hit moves a key to the node for count+1, creating it right after the current node if needed, and drops the old node if it becomes empty. The victim is the first key of the first node: lowest count, and among those the least recently used (A4).

**Q2. Why does the golden test need one shard, no TTL and object-count capacity?**
With several shards, each shard evicts on its own, so the eviction order differs from a single simulator cache. TTL adds time-dependent removals the simulator does not have. Byte capacity depends on value sizes. Removing all three leaves only the policy logic, which must then match exactly.

**Q3. How do you know the golden test is not passing by accident?**
Three checks: it compares every request's hit/miss and evicted keys, not just totals; a negative control replays each expected output with a different policy and must find a difference; a Python test fails if the committed expected files no longer equal what the simulator produces.

**Q4. Why did LFU and SIEVE give identical outputs in some golden cells?**
A key that has not been hit since insertion has LFU count 1 and is unvisited in SIEVE, and both queue such keys by insertion time. In larger caches the popular keys keep being hit, so both policies keep evicting the oldest never-hit key. In small caches they differ in thousands of requests.

**Q5. The profile said Get's write lock was the hotspot. Why did a read lock make things slower?**
About a third of operations still needed the write lock (Sets and the Set after each miss). A Go RWMutex writer must wait for all active readers and makes new readers wait behind it, so readers and writers keep handing the lock back and forth, which costs more than the parallel reads save. A read lock pays only when writes are rare.

**Q6. Why was an interleaved A/B needed?**
Two separate runs of the same unchanged LRU code differed by about 15% (machine drift: temperature, background load, power management). Running the two variants alternately, with an unchanged control, puts both under the same conditions, so a difference is the change, not the machine.

**Q7. Why do more shards help, and what do they cost?**
Each shard has its own lock, so more shards mean fewer goroutines waiting on each lock (lock wait per operation fell 28%). The cost is that each shard evicts among fewer keys, so eviction is less global; here the hit ratio fell by at most 0.1 points. More shards cannot help a single very hot key, which always lives in one shard.

**Q8. Why keep the default at 64 shards when 256 was faster?**
Each shard needs at least one item of capacity, so a default of 256 would reject small caches. The server's shard count is fixed in Phase 6 by the protocol, so 256 is recorded there as a recommendation.
