# Unit 3 study bank: simulator, classic policies, Belady OPT

STUDY BANK (written by Claude, not the owner's answers). These are check questions with model answers for revision. They are not a record of the owner's understanding and never count as an exam pass (amendment A9 d).

Q1. What does a trace-driven simulator do, and why build one before the Go cache?
A. It reads a recorded or generated list of requests and, for each one, checks whether the key is in a simulated cache (hit) or not (miss). On a miss it admits the key and, if full, asks the policy for a victim. It is fast, repeatable and has no network or timing noise, so thousands of policy/size/workload combinations run in minutes. The Go system is later checked against it (golden test, protocol 11).

Q2. Why does the runner, not the policy, hold the cache contents?
A. So the hit/miss rule, capacity rule and warm-up rule are written once and shared by every policy. A policy only says who leaves next. This makes comparisons fair and lets the runner record evictions for the golden test (D-054).

Q3. What is warm-up and why exclude it?
A. The first 10% of requests (floor(0.1 N)). The cache starts empty, so early misses are "cold" misses every policy suffers. Counting them would blur differences between policies. Policies still run during warm-up so their state is normal when counting starts (protocol 9).

Q4. Trace A B A C A, capacity 2. Give hits for FIFO, LRU and OPT.
A. FIFO: m m H m m (C evicts A, the oldest insert) = 1 hit. LRU: m m H m H (C evicts B, least recently used) = 2 hits. OPT: m m H m H (C evicts B, never needed again) = 2 hits.

Q5. How does LFU break ties here, and why does it matter?
A. Among keys with the lowest count, it evicts the least recently used (amendment A4). Without a fixed rule the simulator and the Go server could evict different keys and the golden test would fail for no real reason.

Q6. Explain CLOCK in one breath.
A. Keys sit on a circle with one bit each; a hit sets the bit; to evict, the hand moves round clearing set bits and evicts the first key whose bit is already clear. It approximates LRU with almost no work per hit.

Q7. What is Belady's OPT and why is it not a baseline?
A. It evicts the key whose next request is furthest in the future (never-again keys first). It needs to know the future, so no real cache can run it. It shows the best possible miss ratio for uniform sizes, which tells us how much room any policy, learned or not, has left (protocol P6, A1).

Q8. How is OPT made fast?
A. One backward pass stores, for each request, the index of that key's next request. A max-heap ordered by next use gives the victim in O(log n); outdated heap entries are skipped when they reach the top ("lazy deletion").

Q9. How do we know the simulator is right? Give four checks.
A. (1) Hand-computed tiny traces in tests. (2) OPT is never beaten by any policy, checked in every cell (0 violations in 288 full-size comparisons). (3) Each fast policy matches a slow plain-list reference exactly on random traces. (4) libCacheSim, an established independent simulator, gives the same miss ratios in 180 of 180 cells, to the 4 decimals it prints (docs/validation-unit3.md).

Q10. On W3 (a loop 1.1 times the 10% cache), what should LRU do and why?
A. Almost never hit. In a loop larger than the cache, the key LRU throws out is always the one needed soonest. This is LRU's known worst case and the reason W3 exists.

Q11. On W1 Zipf alpha 1.0 at the 10% cache size, which classic policy is best and how far is it from OPT? What does that mean?
A. LFU, miss ratio 0.2706 against OPT 0.2001, a gap of +35.2% (protocol 7.4). Even the best classic policy leaves a large gap to the offline optimum, so there is room for better policies. It does not show that learning will close it: the modern baselines of Unit 4 come first, and the gap must be measured against them.

Q12. Why is the libCacheSim agreement "within 0.00006" and not exact?
A. libCacheSim prints miss ratios to 4 decimals, so the best possible agreement is half a unit in the last digit (0.00005) plus a little floating-point slack. The tolerance was fixed before the comparison so it could not be widened to fit the results.
