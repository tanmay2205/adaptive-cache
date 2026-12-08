STUDY BANK (written by Claude, not the owner's answers)

# Unit 2 - Workloads and traces: check questions and model answers

These are revision material. They are not the owner's answers, not an exam pass,
and do not close any learning debt in docs/STATE.md (A9d).

**Q1. What is a Zipf distribution, and what does alpha control?**
Rank keys by popularity. Under Zipf, key number i gets requests in proportion to
1/i^alpha. With alpha = 1, key 1 gets 2x the requests of key 2 and 10x those of key 10.
Higher alpha = more skew = a small cache catches more requests. Our W1 uses 0.6 to 1.2.

**Q2. How did we check that W1 really has the alpha we asked for?**
Count requests per key, sort the counts, and fit a straight line to log(count) against
log(rank) over the top 1,000 ranks; minus the slope is alpha (D-049). We first tested the
method on data where the true alpha is known (error <= 0.005), then wrote the pass rule
(within 0.05) before generating the full files. Results: 0.598, 0.801, 1.000, 1.200.

**Q3. Define reuse distance. Compute it for A B C B A.**
The number of distinct other keys requested between two requests to the same key.
Second B: only C in between -> 1. Second A: B and C -> 2. First requests are "cold".
Link to caching: LRU with room for C objects hits exactly when reuse distance < C.

**Q4. Why does W3 (the loop) defeat LRU, and why "10% larger than the cache"?**
Keys are requested in a fixed cycle of 24,720. LRU always evicts the key that will be
needed soonest in a loop, so if the loop is even slightly bigger than the cache, LRU gets
no hits on it. We sized the loop at 1.10x the cache at the 10%-of-footprint size, so the
cliff is visible inside our cache-size grid. Stats confirm every reuse distance is
16,384-32,767.

**Q5. What is a one-hit wonder and which workload is full of them?**
A key requested exactly once. Caching it only wastes space. W4 is 95.2% one-hit
wonders (the scan keys), which is why it tests scan resistance.

**Q6. Why both synthetic and real traces?**
Synthetic workloads isolate one property at a time, so we can explain *why* a policy wins
or loses. Real traces check that nothing important was missed. Each alone is weak.

**Q7. How do we guarantee "same seed -> byte-identical file"?**
A seeded random generator (numpy PCG64 with a SeedSequence), one formatting function,
'\n' line endings on every OS, fixed 3-decimal costs, and a pinned numpy version. We
generated all 12 files twice and compared SHA-256 fingerprints: all equal.

**Q8. Why does W9 reuse W7's exact request sequence?**
So the only difference between W7 and W9 is size and cost. Any change in a result
between them can then be blamed on size/cost alone (a controlled comparison).

**Q9. How does key-hash sampling work, and why not just take the first N requests?**
Hash each key with MurmurHash3 (seed 0); keep the key and all its requests if the low
24 bits of the hash are below 2^24 / 2^k. A kept key keeps its whole history, so reuse
behaviour is unchanged. The start of a trace is warm-up and one time of day, so
"first N" is biased. Halving the rate keeps a subset of the earlier sample.

**Q10. What is still uncertain about the real traces?**
The MSR and Tencent formats came from a secondary source because the SNIA pages were
blocked by a human-verification page; Tencent offset/size units (sectors vs bytes) must
be confirmed from the downloaded file. No real trace has been downloaded yet, and R1's
client id is only an unvalidated session proxy.

**Defend it in 30 seconds:** "We built 12 seeded synthetic workloads, each designed to
expose one property, froze their parameters before any policy ran, and checked each
property with thresholds written before the data existed: 63 of 63 passed. Real-trace
loaders exist and pass on hand-made samples; the real data is the next step."
