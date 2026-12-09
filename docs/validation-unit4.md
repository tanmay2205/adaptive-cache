# Validation note: Unit 4 modern baselines

**What was checked.** Our SIEVE, S3-FIFO and W-TinyLFU against libCacheSim 0.3.5 (commit 9fb64ef, built in Docker, outside the repo). Same setup as Unit 3 (D-058): 12 synthetic workloads; sizes 1%, 10% and 40%; object count; no warm-up; keys mapped to numbers in order of first appearance. libCacheSim policies used: `sieve`, `s3fifov0` (the authors' original S3-FIFO, D-062) and `wtinyLFU`. The tolerance was fixed before the run: 0.00006 for SIEVE and S3-FIFO (libCacheSim prints 4 decimals), and 0.01 for W-TinyLFU (D-063).

**Results** [RAN-CC]:
- SIEVE: 36 of 36 cells match.
- S3-FIFO: 36 of 36 cells match.
- W-TinyLFU: 29 of 36 cells are within 0.01. Seven fail, by 0.017 to 0.144 (W1 α=0.6 at 10%; W3, W5 and W6 at 1% and 10%).
- Raw output: docs/evidence/unit4/inc4_libcachesim_output.txt. Table: results/unit4/xcheck_modern.csv.

**Why W-TinyLFU differs.** I read libCacheSim's code and found three choices that differ from the [TinyLFU] paper:
1. A counting Bloom filter instead of a count-min sketch, with a sample of 32 × the main cache and no doorkeeper.
2. Its SLRU fills main into the first segment that has room. So while the cache fills, 80% of main goes into the protected segment without ever being hit.
3. An extra +1 to the candidate after every admission contest.

A throwaway variant of our code with those three choices brings 5 of the 7 failing cells within 0.01. W3 (a loop, where every key ties) stays 0.02 to 0.03 off. No bug was found in our version. Evidence: inc4_diag_wtlfu.*, inc4_diag2_wtlfu.*.

**Decision.** The owner kept the paper-faithful version and waived this check for W-TinyLFU (D-068). The rule was not changed after the run.

**Limits.**
- Object count only; byte capacity is not checked.
- Synthetic workloads only.
- Agreement is to 4 decimals.
- The diagnosis variant is approximate: its hash differs from libCacheSim's.
