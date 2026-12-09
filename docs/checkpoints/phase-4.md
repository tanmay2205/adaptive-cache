# CHECKPOINT: Unit 4 (Modern baselines and the headroom gate), blueprint Phase 4
Date: 2026-12-09
Last work commit: 3706608. Checkpoint commit: the commit that adds this file; tag phase-4 on it.
Approval: owner started Unit 4 ("Start Unit 4") and chose in chat 2026-12-09: S3-FIFO = authors' code (D-062); W-TinyLFU = paper + 0.01 tolerance (D-063); after the failed check, "Investigate first", then "Waiver + keep paper version" and "Keep D-065, state the caveat" (D-068).

## Implementation summary
1. sim/policies/modern.py: SIEVE from [SIEVE] Algorithm 1 (D-061); S3-FIFO following libCacheSim S3FIFOv0, the authors' code (D-062); W-TinyLFU from [TinyLFU] Sections 3-4 with count-min sketch, doorkeeper and reset (D-063, D-064).
2. Tests: hand-worked traces for each policy, plain-list references (SIEVE from Algorithm 1, S3-FIFO transcribed from S3FIFOv0, W-TinyLFU queue logic with exact counts) compared on random traces.
3. Cross-check script and MRC script extended with the modern policies (`--set modern`, `--set all`).
4. Headroom analysis sim/analysis/headroom.py: best heuristic per cell (protocol 13.2), gap to OPT, ROOM per trace, heat map, gate verdict under rule D-065 fixed before the run.
5. Baseline configuration record docs/baselines.md (protocol Section 4, B1). Validation note docs/validation-unit4.md. Study bank docs/learning/unit-4-study-bank.md (Claude-written).

## Commands executed and actual results [RAN-CC]
- pytest: 235 passed (docs/evidence/unit4/inc5_pytest.txt)
- xcheck compare --set modern: cells=108 matched=101 mismatched=7 (all W-TinyLFU) (inc4_compare.txt)
- mrc --set all: workloads=12 rows=576 seconds=658, opt_sanity_violations=0 (inc5_mrc_run.txt)
- headroom: PROCEED on all 8 H1 pool traces (inc5_headroom.txt); sensitivity without W-TinyLFU (inc5_wtlfu_sensitivity.txt)

## Key results (heuristics and OPT only; no learned policy exists yet)
- Best heuristic per cell (72 cells): S3-FIFO 35, W-TinyLFU 13, LFU 12, CLOCK 7, SIEVE 3, LRU 2.
- ROOM (largest possible per-trace gain over the best heuristic): W1 18-23%, W3 2.8%, W4 8.1%, W5 18.2%, W6 21.2%.
- Control: W2 (uniform random) has ROOM 24.5%, the largest. The gap to OPT there comes from OPT knowing the future, not from any pattern. ROOM is therefore a necessary condition for learning to help, not evidence of a learnable pattern. The real test of patterns is the W2 control rule of protocol 13.5 in Phase 8.
- Full tables: results/unit4/headroom.md; heat map results/unit4/headroom_heatmap.png.

## Gate decision (blueprint Phase 4, rule D-065)
PROCEED with learned eviction as planned. Every pool trace has ROOM >= 2%; the verdict is the same without W-TinyLFU. Focus first on the traces with the most room among the patterned ones (W1, W5, W6); W3 has little room (2.8%). Caveat above: the rule cannot separate patterned from random traces.

## EXIT CRITERIA TABLE
| # | Criterion (blueprint Phase 4) | Status | Evidence |
|---|---|---|---|
| 1 | 3+ modern baselines implemented | PASS | SIEVE, S3-FIFO, W-TinyLFU; tests pass |
| 2 | Miss ratios agree with libCacheSim | PASS for SIEVE (36/36) and S3-FIFO (36/36); W-TinyLFU FAIL 29/36, OWNER WAIVER | D-066, D-068; differences traced to three libCacheSim design choices |
| 3 | Headroom heat map | PASS | results/unit4/headroom_heatmap.png |
| 4 | Gate decision written down with the evidence | PASS | this file, D-065, D-067, results/unit4/headroom.md |

## Verdict
UNIT PASSED WITH ONE OWNER WAIVER (W-TinyLFU cross-check, D-068). Owner understanding is not tested by this verdict; the study bank is Claude-written and is not an exam (A9 d).

## Unresolved problems
1. W-TinyLFU is not validated cell for cell; any result where it is the best heuristic must carry the D-066 note.
2. Byte capacity and Belady-size are not built or run. Blueprint Phase 4 does not need them (A1a: the gate uses object count); the Unit 3 checkpoint had placed them in Unit 4. They are needed before the first byte-capacity experiment (E1 in Phase 14, or earlier if a unit needs it). Owner to confirm where.
3. S3-FIFO admits objects larger than its small queue in byte mode; libCacheSim refuses them (D-062).
4. The headroom gate is weak (W2 caveat).
5. Optional rows ARC and LeCaR were not run.
6. Carried: Unit 2 real traces not downloaded (R2/R3 formats UNVERIFIED, R1 cluster choice); DEBT D-043/D-044; libCacheSim build outside the repo.
