# Unit 5A study bank

STUDY BANK (written by Claude, not the owner's answers). Check questions with model answers for revision. They are not a record of the owner's understanding and not an exam pass (A9 d). Background: docs/learning/unit-5a-concepts.md.

**Q1. Why does Get take the write lock, not the read lock?**
Because a hit changes the policy's state: LRU moves the key to the newest end of its list. Two goroutines doing that under a read lock would modify the list at the same time, which is a data race. Only operations that change nothing (Contains, Len, Used) use the read lock.

**Q2. What does sharding buy, and what does it cost?**
It buys parallelism: requests for keys in different shards take different locks. It costs exact global eviction order: each shard evicts on its own, so a key can be evicted from a full shard while another shard has room. With 1 shard there is no such effect.

**Q3. How does the store delete a key from its key list in O(1)?**
Swap-delete. It moves the last key in the slice into the deleted key's position, updates that key's entry in the index map, and shrinks the slice by one. Order is lost, but sampling does not need order.

**Q4. How are k random distinct keys picked in O(k)?**
Partial Fisher-Yates. For i from 0 to k-1, pick a random position j from i to n-1, swap positions i and j (fixing the index map), and take the key now at i. After k steps, positions 0 to k-1 hold k distinct, uniformly chosen keys.

**Q5. Why both lazy expiry and a sweeper?**
Lazy expiry costs nothing extra and makes an expired key vanish the moment it is read. But an expired key that is never read again would stay in memory forever. The sweeper finds those over time by sampling, and it holds only one shard's lock, for a few keys, at a time.

**Q6. Why is a Set over an expired key a fresh insert and not a hit?**
An expired key is logically gone. Treating the Set as a hit would keep its old position in the policy (for FIFO, near the front), as if the key had been in the cache all along. The test TestSetOverExpiredKeyIsAFreshInsert shows the difference.

**Q7. What did the race detector catch, and what does that tell you?**
It caught the test reading shard internals without a lock while the sweeper goroutine was still writing them. The store was right, the test was wrong. It shows that -race really detects races on this machine, and that a race in test code is a real bug too.

**Q8. Why does the store take a `Now func() time.Time` option?**
So that tests can control time. A fake clock moves forward on command, so TTL tests run instantly and give the same result every time, with no sleeps.

**Q9. Why is the policy not thread-safe itself?**
Because the store always calls it under the shard's lock. Adding a second lock inside the policy would cost time and protect nothing. The rule is written in the package comment, so a future caller knows it must hold the lock.
