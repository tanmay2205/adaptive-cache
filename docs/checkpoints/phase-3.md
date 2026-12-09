# CHECKPOINT: Unit 3 (Trace-driven simulator, classic policies and Belady OPT), blueprint Phase 3
Date: 2026-12-09
Last work commit: b600930 (3 inc 5). Checkpoint commit: the commit that adds this file; tag phase-3 on it.
Approval: owner message in chat 2026-12-09, "continue with the cross-check and checkpoint".

## Implementation summary
1. sim/runner.py: run(trace, policy, capacity) with object or byte capacity, 10% warm-up, GET/SET/DELETE rules, eviction recording for the later golden test (D-054).
2. Policies: FIFO, LRU, LFU (A4 ties, O(1) buckets), CLOCK (D-055); Belady OPT with next-use precompute and lazy heap (D-056).
3. Miss-ratio curves: 5 policies x 12 workloads x 6 sizes, object-count capacity, part of block E1 (D-057). Plots and summary in results/unit3/.
4. libCacheSim cross-check: 180 of 180 cells match (D-058, D-059). Validation note docs/validation-unit3.md.
5. Study bank docs/learning/unit-3-study-bank.md (Claude-written, 12 questions).

## Commands executed and actual results [RAN-CC]
- pytest: 157 passed (docs/evidence/unit3/inc5_pytest.txt)
- mrc grid: workloads=12 rows=360 seconds=252, opt_sanity_violations=0 (inc4_mrc_run.txt)
- xcheck compare: cells=180 matched=180 mismatched=0 missing=0 tolerance=6e-05 (inc5_compare.txt)

## Key results (baseline policies only; no learned policy exists yet)
- W1 Zipf a=1.0, 10% cache: FIFO 0.3470, LRU 0.3137, CLOCK 0.3050, LFU 0.2706, OPT 0.2001; best classic (LFU) is +35.2% above OPT.
- W3 loop: FIFO, LRU, LFU and CLOCK miss 100% at sizes up to 10% (loop longer than the cache); OPT 0.1812 at 10%.
- W2 uniform control: the four classic policies are within 0.001 of each other at every size.
- W5 popularity shift: LFU is the worst classic policy at every size below 40%.
Full tables: results/unit3/summary.md.

## EXIT CRITERIA TABLE
| # | Criterion (blueprint Phase 3) | Status | Evidence |
|---|---|---|---|
| 1 | All hand-checked tests pass | PASS | 157 passed, inc5_pytest.txt |
| 2 | Match with libCacheSim on the validation set | PASS | 180/180 cells within 0.00006 (blueprint minimum: 3 traces x 3 sizes) |
| 3 | OPT never worse than any other policy on any run | PASS | 0 violations in 288 full-size comparisons; 240 random-trace comparisons in tests |
| 4 | Deliverables: simulator, 4 classic policies + OPT, tests, validation note, first graphs | PASS | sim/runner.py, sim/policies/, sim/tests/, docs/validation-unit3.md, results/unit3/*.png |

## Verdict
UNIT PASSED (all four criteria PASS with [RAN-CC] evidence). Owner understanding is not tested by this verdict; the study bank is Claude-written and is not an exam (A9 d).

## Unresolved problems
1. Byte capacity is implemented and unit-tested but not cross-checked and not yet run at full size (Unit 4, with Belady-size).
2. libCacheSim agreement is to 4 decimals only.
3. Unit 2 open items still open: real traces not downloaded, R2/R3 formats UNVERIFIED, R1 cluster choice.
4. DEBT from D-043/D-044 still owed (criterion-7 retry, Q1-Q3, Unit 1 notes, Unit 1 exam).
5. libCacheSim build lives outside the repo (D:/Coding/ext); rebuilding needs the commit hash in D-058.
