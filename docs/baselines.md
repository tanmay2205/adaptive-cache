# Baseline configuration (protocol Section 4, rule B1)

Fixed in Unit 4 on 2026-12-09, before any learned policy exists. One configuration per baseline, no per-trace tuning. Code: `sim/policies/`. A change here is a DEVIATION (protocol Section 17).

| Baseline | Source | Fixed configuration | Decision | Checked against libCacheSim 0.3.5 |
|---|---|---|---|---|
| FIFO | textbook | evict the oldest insert | D-054 | `fifo`, exact (D-059) |
| LRU | textbook | evict the oldest last access | D-054 | `lru`, exact (D-059) |
| LFU | textbook | lowest count while cached; ties to the least recently used (A4) | D-055 | `lfu`, exact (D-059) |
| CLOCK | textbook | 1 reference bit, new key bit 0, hit sets 1 | D-055 | `clock`, exact (D-059) |
| SIEVE | [SIEVE] Algorithm 1 | no parameters; DELETE passes the hand towards the head | D-061 | `sieve`, exact, 36/36 (D-066) |
| S3-FIFO | authors' code libCacheSim S3FIFOv0 | small int(0.1C), main C - int(0.1C), ghost int(0.9C) keys, move to main at counter >= 2, main reinsertion counter min(c,3)-1 | D-062 | `s3fifov0`, exact, 36/36 (D-066) |
| W-TinyLFU | [TinyLFU] Sections 3-4 | window max(1, int(0.01C)) LRU; SLRU main, protected int(0.8 main); count-min 4 x pow2 >= C, 4-bit; doorkeeper ~1% FP for W; W = 10C; strict > admission; blake2b fixed key | D-063, D-064 | `wtinyLFU`, tolerance 0.01: 29/36 pass, 7 FAIL (up to 0.144); traced to libCacheSim's sketch, SLRU fill rule and extra count (D-066). Status pending owner decision |
| OPT | Belady | evict the farthest next use; no future use first, oldest last access first; object count, uniform sizes only (A1a) | D-056 | `belady`, exact (D-059) |
| Belady-size | protocol 12.3 | not built yet: needed only for byte-capacity runs, which Unit 4 does not run (A1a: the gate uses object count) | - | - |

Known limits:
- S3-FIFO in byte mode admits objects at least as large as the small queue; libCacheSim refuses them (D-062). Byte mode is not cross-checked.
- Optional rows (ARC, LeCaR) were not run, so they are run on no workload (protocol Section 4).
