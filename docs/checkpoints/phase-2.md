# CHECKPOINT: Unit 2 (Workloads and traces), blueprint Phase 2
Date: 2026-12-09
Last work commit: 9c160d4 (2 end). Checkpoint commit: the commit that adds this file; tag phase-2 on it.
Approval: owner message in chat 2026-12-09, "proceed with the development and later units and phases" (D-053). ASSUMPTION: this message is the CHECKPOINT command for Unit 2.

## Implementation summary
1. Trace CSV format module and strict validator (D-047).
2. Frozen workload parameters and generators W1-W9, 12 instances of 2,000,000 requests, seed 0 (D-048).
3. Trace statistics: unique keys, one-hit fraction, fitted Zipf alpha, size and cost distributions, reuse-distance histogram (Fenwick tree) (D-049).
4. MurmurHash3 key/session-hash sampling with manifest, cap and floors (D-050).
5. Loaders for R1 Twitter, R2 MSR Cambridge and R3 Tencent, tested on hand-written fixtures; download scripts written, not run (D-051).
6. Pre-registered property checks, written before the full-size statistics were seen (D-052).
7. Workload catalogue docs/workloads.md; statistics results/workloads/stats/*.json; study bank docs/learning/unit-2-study-bank.md (Claude-written).

## Commands executed and actual results [RAN-CC]
- pytest: 52 passed (docs/evidence/unit2/checkpoint_pytest.txt)
- check_unit2: 63 passed, 0 failed (docs/evidence/unit2/inc8_checks.txt)
- full-size generation twice: 12 of 12 files byte-identical (docs/evidence/unit2/inc8_generate_and_stats.txt)

## EXIT CRITERIA TABLE
| # | Criterion (blueprint Phase 2) | Status | Evidence |
|---|---|---|---|
| 1 | Same seed gives a byte-identical file | PASS | inc8_generate_and_stats.txt, SHA-256 in docs/workloads.md |
| 2 | Stats script confirms intended property (W1 fitted alpha close to target) | PASS | W1 alpha 0.598/0.801/1.000/1.200 vs 0.6/0.8/1.0/1.2; 63/63 checks |
| 3 | Deliverable: 8+ generators in sim/workloads/ | PASS | W1-W9 in sim/workloads/generators.py |
| 4 | Deliverable: loaders for at least 3 real traces | PASS, with limits | Loaders tested on fixtures only; R2/R3 formats UNVERIFIED (secondary source) |
| 5 | Deliverable: stats report per workload | PARTLY | Synthetic: done. Real traces: NOT DONE, data not downloaded |

## Verdict
UNIT PASSED WITH OPEN ITEMS. Exit criteria 1 and 2 PASS. The real-trace part (download, format check, R1 cluster choice, real-trace statistics) is carried as an open item and must be closed before any policy runs on R1-R3 (first needed in Unit 4 / headline results; Unit 3 uses synthetic workloads only).

## Unresolved problems
1. Real traces R1-R3 not downloaded; licences to be re-read on download day; R1 cluster and R2/R3 volume choice open.
2. R2/R3 field formats UNVERIFIED (SNIA pages showed a bot check).
3. R1 session proxy (client id) not validated.
4. DEBT from D-043/D-044 (criterion-7 retry, Q1-Q3, Unit 1 notes, Unit 1 exam) still owed.
