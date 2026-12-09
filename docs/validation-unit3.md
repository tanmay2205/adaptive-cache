# Simulator validation note (Unit 3, blueprint Phase 3)

Date: 2026-12-09. All results below are [RAN-CC]: commands run by Claude in this session, raw output saved under docs/evidence/unit3/.

## What was checked

| Check | Scope | Result | Evidence |
|---|---|---|---|
| Hand-computed tiny traces | runner (warm-up, DELETE, byte mode, capacity rounding), FIFO, LRU, LFU (A4 ties), CLOCK, OPT | all pass | sim/tests/test_runner.py, test_classic.py, test_opt.py |
| OPT sanity property on random traces | 20 traces x 3 sizes x 4 policies | OPT never had fewer hits | sim/tests/test_opt.py |
| Differential test against slow plain-list references | 5 policies x 12 random traces, exact hit and eviction sequence | 60 of 60 identical | sim/tests/test_reference_impls.py |
| OPT sanity property on full-size runs | 12 workloads x 6 sizes x 4 policies, after warm-up | 0 violations | inc4_mrc_run.txt |
| Cross-check against libCacheSim | 12 workloads x 3 sizes (1%, 10%, 40%) x FIFO, LRU, LFU, CLOCK, OPT; 180 cells | 180 of 180 within tolerance; largest difference 0.00005 | results/unit3/xcheck.csv, inc5_compare.txt |

Total tests at the end of Unit 3: see docs/evidence/unit3/inc5_pytest.txt.

## Cross-check set-up (D-058)

- libCacheSim commit 9fb64effd98517b3939f64b1da806be0ade518fa (version 0.3.5), built in a local Docker image (ubuntu:24.04 plus its listed apt packages), kept outside this repo.
- Inputs: each synthetic workload rewritten as `time,id,size` with numeric ids in first-seen order and size 1. Commands: docs/evidence/unit3/inc5_libcachesim_run.sh.
- FIFO, LRU, LFU, CLOCK: `cachesim ... fifo,lru,lfu,clock <capacities> --ignore-obj-size 1`. OPT: `traceConv` to oracleGeneral, then `cachesim ... belady <capacities> --ignore-obj-size 1`.
- Same integer capacities on both sides, no warm-up on either side.
- Match rule, fixed before the comparison: |MR_ours - MR_libCacheSim| <= 0.00006, because cachesim prints 4 decimals.

## Limits

- libCacheSim prints miss ratios to 4 decimals, so agreement is shown to about +/- 100 misses in 2,000,000 requests, not to the exact count. The differential tests give exact agreement, but only against our own reference code.
- Only object-count capacity and synthetic workloads were cross-checked. Byte capacity and real traces are not covered yet.
- The cross-check ran without warm-up; the Unit 3 graphs use the protocol's 10% warm-up, which is the same code with counting started later.
- Its LFU and CLOCK defaults were read in its source before the run (Clock init-freq=0 with a 1-bit counter; LFU evicts the head of the lowest-count list and appends on a hit). They follow the same rules as ours (D-055).
