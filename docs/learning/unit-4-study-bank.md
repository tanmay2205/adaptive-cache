# Unit 4 study bank

STUDY BANK (written by Claude, not the owner's answers). These are check questions with model answers for revision. They are not a record of the owner's understanding and not an exam pass (A9d).

**Q1. Why compare against SIEVE, S3-FIFO and W-TinyLFU, not only LRU and LFU?**
Recent papers ([SIEVE], [S3-FIFO]) show that simple modern heuristics beat LRU on most traces and are used in production libraries. A learned policy that only beats LRU proves little; the protocol compares against the best of all seven heuristics in each cell (13.2).

**Q2. SIEVE and CLOCK both keep one bit per object. What is the one real difference?**
Where a surviving object goes. CLOCK (FIFO-reinsertion) moves a visited object back to the head, mixed with new objects. SIEVE leaves it in place and moves the hand instead, so new objects stay together near the head and are examined (and evicted) quickly: "quick demotion". Test `test_sieve_differs_from_clock` shows one trace where they evict different keys.

**Q3. Walk through S3-FIFO on a one-hit wonder.**
It enters the small queue S (10%). If it is not hit at least twice before it reaches the end of S, it is evicted and only its key goes to the ghost queue G. If it is requested again while its key is in G, it goes straight to the main queue M. So most one-time objects use only a small part of the cache for a short time.

**Q4. Why did we follow libCacheSim's S3FIFOv0 code rather than the paper's Algorithm 1?**
The two differ in small ways (when M is evicted after a promotion, ghost removal, rounding). Algorithm 1 as written needs several evictions per step, which our runner does not support. S3FIFOv0 is the authors' own implementation, labelled as the one used in the paper, and lets the cross-check be exact. The owner chose this (D-062); each difference is logged.

**Q5. What does TinyLFU decide, and with what data?**
Admission, not eviction: when a new candidate competes with the cache's victim, the one with the higher estimated recent frequency stays. Frequencies come from a count-min sketch (small 4-bit counters, several hash rows, take the minimum) with a doorkeeper Bloom filter in front for first-time keys, and a reset that halves all counters every W requests so the counts stay recent.

**Q6. Why does W-TinyLFU add a 1% LRU window?**
Plain TinyLFU rejects new items that have not built up frequency, which fails on bursts of requests to new keys. The window admits everything for a short time, so a burst can hit in the window and build frequency before competing for the main cache.

**Q7. Why is W-TinyLFU checked with a tolerance of 0.01 instead of exactly?**
libCacheSim's version uses a different counter structure, its own hash, a 32x sample and no doorkeeper. The hash collisions and reset points differ, so numbers cannot match exactly. The tolerance was fixed before the run (D-063); the other policies are checked to 4 decimals.

**Q8. What is headroom, and why measure it before building any model?**
The gap between the best heuristic and OPT in each cell. No policy can beat OPT (object count, equal sizes), so where the gap is tiny, learning cannot help, whatever the model. It tells us where to focus the learned-eviction work.

**Q9. How was the gate threshold chosen, and why is 2% not tuning?**
The protocol's success rule (13.4-13.5) says learning helps on a trace only if the mean gain over the best heuristic across the six sizes is at least 2%. The largest gain possible on a trace is the same mean computed with OPT in place of the learned policy (ROOM). If ROOM is below 2%, success is impossible there. The threshold comes from the frozen protocol and was written down (D-065) before the Unit 4 run.

**Q10. Is a large ROOM a promise that learning will help?**
No. ROOM is an upper bound. OPT knows the future; a learned policy only predicts it, and closes part of the gap at best. A large ROOM only means the experiment is worth running.

**Q11. The W2 control has the largest ROOM. Does that break the project?**
No, but it limits what ROOM can say. On uniform random keys no policy that predicts from the past can beat the others, yet OPT still does far better because it knows the future. So ROOM measures "future knowledge gap", not "learnable pattern". The real test is protocol 13.5: a learned policy that helps on W2 signals a bug or leakage. ROOM only rules out traces where even OPT barely helps.

**Q12. Why keep W-TinyLFU when it failed the cross-check?**
The failure was explained, not ignored: libCacheSim's version differs from the paper in three named ways, and copying those three into a test variant reproduced most of libCacheSim's numbers. The owner chose the paper-faithful version and waived the check (D-068). The rule itself was not changed after the run, and the failure is reported.
