# CHECKPOINT: Unit 8A (learned eviction, models and simulator), blueprint Phase 8 first half
Date: 2026-12-14
Checkpoint commit: the commit that adds this file (tag only after owner review).
Approval: owner in chat 2026-12-10, "pushed, start Unit 8A"; choices D-110 ("Install from PyPI", "Run 9 units now", "S3-FIFO until 50%", "Full primary + K sweep"); "Model in every cell" (D-112); "Resume runs" after the pause.

## Implementation summary
1. requirements.txt pins scikit-learn 1.10.0, lightgbm 4.7.0, scipy 1.18.1 (D-110).
2. sim/experiments/e2_baselines.py: the 7 heuristics of H and OPT on 13 traces x 6 sizes, scored on the validation and test windows (inc 1).
3. sim/policies/learned.py: sampled eviction. On each eviction, draw K cached keys, compute their 12 features from the past only (ml/features.FeatureState), evict the lowest keep score. Before the end of the training segment it runs S3-FIFO (D-110). Includes a future-rewrite leakage test (inc 2).
4. ml/trees.py: CompiledForest, a numpy evaluation of LightGBM trees equal to LightGBM's raw score within 1e-9 (inc 3). ml/build_datasets.py builds the 78 datasets (13 traces x 6 sizes, seed 0).
5. ml/train.py: LR (LogisticRegression, Ridge for L3) and LightGBM g20 (20 trees, depth <= 3) and g50 (50 trees, depth <= 4) per label L1, L2, L3, trained on training-segment rows only; AUC, Brier and ECE as information (D-111, inc 4).
6. sim/experiments/e2_learned.py: validation sweep and test runs, one CSV per job, resumable (inc 5). sim/analysis/e2_analysis.py and e2_select.py: best heuristic, per-trace value, selection, H1 rules, Holm (inc 6).
7. sim/policies/cache_level.py, sim/experiments/e2_cache_level.py: the cache-level arm, S3-FIFO whose small-queue share is chosen every 20,000 requests by a depth-3 tree (D-113, inc 7).
8. sim/analysis/e2_h1.py (H1 report, headroom, figure), e2_test_metrics.py and e2_metrics_summary.py (test-segment AUC, GBDT importance), e2_leakage.py (leakage audit repeat) (inc 8).
9. sim/experiments/e2_cost.py and sim/analysis/e2_cost_table.py: the simulator cost table (inc 9).

## Commands executed and actual results [RAN-CC]
- python -m pytest: 325 passed (2026-12-14, before the checkpoint; docs/evidence/unit8a/final_pytest.txt). No Go code changed in this unit.
- Baselines: results/unit8a/e2_baselines.csv (1,248 rows); 0 cells where a heuristic beat OPT.
- Validation sweep: 486 jobs, results/unit8a/e2_val/; selection: results/unit8a/selection.md.
- Test runs: results/unit8a/e2_test/ (2 primaries x 78 cells x seeds 1-5), e2_ksweep/ (78 jobs), e2_cache_level/ (78 cells x 5 seeds); log results/unit8a/e2_test_output.txt.
- H1: results/unit8a/h1_report.md, h1.json, h1_per_trace.png.
- Model metrics: results/unit8a/test_metrics.csv, gbdt_importance.csv, test_metrics_summary.txt.
- Leakage audit repeat: results/unit8a/leakage_8a_output.txt (0 failures); tests docs/evidence/unit8a/leakage_repeat_pytest.txt (69 passed).
- Cost: results/unit8a/e2_cost.csv, cost_table.md (5 repetitions, ENVIRONMENT.md refreshed 2026-12-14 10:21).

## H1: written answer (negative)
We propose and evaluate two learned eviction policies, logistic regression (Learned-lr-l3-K16) and a 20-tree LightGBM (Learned-g20-l3-K8). Both score K sampled cached objects by predicted log distance to the next request (label L3).

**Answer: negative.** On the test window, scored against the best heuristic of each cell:
- Neither primary policy helps on any trace (rule 13.5).
- Neither meets "learning helps overall" (rule 13.4).
- So H1 is not supported under the protocol, by part (a) of its disproof condition.

This is limited to the 9 of 11 pool units that exist (R2 and R3 are not prepared, D-110), to the simulator, and to object-count capacity.

| | LR | GBDT | Cache-level arm (comparison only) |
|---|---|---|---|
| Pool mean per-trace value | -4.67% | -5.59% | -2.75% |
| 95% bootstrap CI | [-9.22%, -1.83%] | [-10.94%, -1.58%] | [-7.14%, -0.09%] |
| Median | -2.13% | -2.58% | -0.13% |
| 10th percentile | -8.73% | -14.76% | -7.24% |
| Wilcoxon one-sided p (Holm, 2 tests) | 1.000 | 1.000 | not tested |
| Traces meeting 13.5 | none | none | none |
| W2 control met (would mean a bug) | no | no | no |

Against FIFO both primaries are better on every pool trace (mean +14.9% LR, +14.7% GBDT). So the models learned something useful. It was not enough to beat S3-FIFO, W-TinyLFU or CLOCK, which are the best heuristics in most cells (S3-FIFO is best in 29 of 54 pool cells).

### Where learning helped, did nothing, or hurt (record item)
ASSUMPTION (D-114): "helped" = meets 13.5; "did nothing" = per-trace value between -1% and +2%; "hurt" = below -1%.

| Trace | LR | GBDT | Cache-level arm |
|---|---|---|---|
| W1_zipf_a0.6 | hurt (-3.19%) | hurt (-2.58%) | nothing (-0.13%) |
| W1_zipf_a0.8 | hurt (-5.48%) | hurt (-2.55%) | nothing (+0.15%) |
| W1_zipf_a1.0 | hurt (-1.93%) | hurt (-3.03%) | nothing (-0.04%) |
| W1_zipf_a1.2 | hurt (-2.13%) | hurt (-3.50%) | nothing (-0.03%) |
| W3_loop | hurt (-3.94%) | hurt (-12.35%) | hurt (-19.46%) |
| W4_scan | hurt (-21.73%) | hurt (-24.40%) | nothing (-0.83%) |
| W5_shift | hurt (-1.31%) | nothing (-0.85%) | hurt (-4.19%) |
| W6_burst | hurt (-1.63%) | hurt (-2.19%) | nothing (-0.06%) |
| R1_cluster45_sampled | nothing (-0.71%) | nothing (+1.12%) | nothing (-0.18%) |
| W2_uniform (control) | nothing (-0.07%) | nothing (-0.07%) | nothing (-0.05%) |
| W7_session (reported) | nothing (-0.87%) | hurt (-4.39%) | nothing (+0.17%) |
| W8_sizecost (reported) | hurt (-5.37%) | hurt (-2.52%) | nothing (+0.21%) |
| W9_session_sizecost (reported) | nothing (-0.86%) | hurt (-4.39%) | nothing (+0.17%) |

The closest case to a win: GBDT on R1, the real trace, is positive at all 6 sizes (+0.70% to +1.80%) and in all 5 seeds (+1.10% to +1.13%). It closes 7.3% of the gap between the best heuristic and OPT. It stays below the 2% bar, so it is "did nothing" by D-114 and is not a claim.

### Headroom closed
The question (blueprint Phase 8): did learning close any of the gap between the best heuristic and OPT?
- **Pool traces:** neither primary closed any of it, except GBDT on R1 (+7.3%).
- **The arm:** the cache-level arm closed 0.1-2.2% on the W1 traces and 0.4% on W6, and moved away from OPT elsewhere. Every figure is in results/unit8a/h1_report.md.

## Cost table (simulator side; results/unit8a/cost_table.md)
- **Model size:** LR has 168 bytes of parameters; GBDT has 11,340 bytes.
- **One model call** on the K candidates, median over the 6 measured cells (W1_zipf_a1.0 and R1 at 1%, 10% and 40%): LR 10.6-16.0 µs, GBDT 24.2-39.4 µs.
- **Whole eviction decision** (sample K keys, compute features, score):
  - median: LR 59.1-82.8 µs, GBDT 52.4-80.6 µs;
  - p99: 152-185 µs.
- **Simulator throughput:** 91-97% lower than plain S3-FIFO on the same requests. Most of the cost is the per-request Python feature update.
- **Feature state:** 74-196 MB. It holds every key seen and drops a key only on DELETE.
- **What these are:** Python simulator timings, not system numbers. The H4 limits of 13.6 apply to the Go system (E3, Unit 8B).

## EXIT CRITERIA TABLE (workflow protocol Unit 8A; blueprint Phase 8 simulator-side items)
| # | Criterion | Status | Evidence |
|---|---|---|---|
| 1 | Model ladder: LR and small LightGBM (20-50 shallow trees) | PASS | ml/train.py; g20 and g50 in the validation sweep; ml/tests/test_train.py, test_trees.py |
| 2 | Trained per label design (L1, L2; L3 added); AUC and calibration reported for information, decision metric is miss ratio | PASS WITH NOTE | Validation: results/unit8a/e2_val/*.metrics.csv (AUC, Brier, ECE for L1/L2). Test: test_metrics_summary.txt (mean test AUC 0.807 GBDT, 0.799 LR). The primaries use L3, a regression, so they have no calibration (D-111). 3 W3 cells have no L1 AUC (single class) |
| 3 | Learned policy in the simulator, sampled eviction, K = 8, 16, 32, 64, against all baselines on all workloads and sizes | PASS | Validation sweep (all K, labels and configs, 9 pool units x 6 sizes). Test: primaries on 13 traces x 6 sizes x 5 seeds; K sweep at 1%, 10% and 40% (D-110) |
| 4 | Headroom: did learning close any of the gap, and where | PASS | h1_report.md "Headroom closed" |
| 5 | Cache-level arm | PASS | D-113; h1_report.md |
| 6 | Cost: time per scoring decision, per eviction, memory of model and features, throughput impact in a micro-benchmark | PASS (simulator side) | cost_table.md, 5 repetitions. The system-side cost is Unit 8B |
| 7 | Written H1 answer (positive, mixed or negative) | PASS: negative | section above |
| 8 | Record which workloads learning helped, did nothing on, or hurt | PASS | table above (rule D-114) |
| 9 | Results from results/*.csv only | PASS | every number above is produced from results CSVs by the sim/analysis scripts |
| 10 | Leakage audit repeated; tests on future data only | PASS | leakage_8a_output.txt: 78 cells, 5,850 result rows, 0 failures (training rows before validation start, training labels inside the training segment, trace hashes, model start in [val start, test start), test window = test segment); leakage tests 69 passed |
| 11 | Optional offline sequence model | NOT DONE (optional) | not built: needs PyTorch (D-110) |
| 12 | Comparison graphs | PASS | results/unit8a/h1_per_trace.png |

Out of scope here (Unit 8B): export, the Go loader and its equality test, the Go learned policy, and the simulator-vs-system comparison.

## Notes the owner must see
- **The answer is negative.** Under protocol 3, H1 is "not supported", and 13.10 says that is a result, not a project failure (P2). It still holds back Phase 9 claims that build on a learned policy. Phase 8's "Defend it" covers this case: the guard (Phase 9) and the prefetch and value-score work still contribute.
- **The pool is incomplete (9 of 11) and only object-count capacity was run.** Protocol 13.4 allows up to 6 Holm tests (2 policies x 3 capacity measures); 8A ran 2. Byte-capacity runs and R2/R3 remain before Phase 14 (D-110, D-114).
- **The primaries use L3 only (D-112 deviation).** L2 had no model in 22 of 54 pool cells and L1 none in 3 W3 cells. The label variants exist only on the validation window, as sensitivity.
- **W4_scan is the worst trace.**
  - LR at 40% loses 114.6% against the best heuristic.
  - Its test-segment AUC there is 0.019: the ranking is almost exactly reversed (training AUC 0.995, validation 0.250).
  - Exploratory reading: the scan pattern differs between training and test, so a model fitted on the past ranks the future wrongly.
  - The headroom column shows ~0% closed there because the best heuristic equals OPT in the cells with the largest losses.
- **Larger K was worse** for both models (K sweep, sensitivity only: LR K8 -5.54% down to K64 -10.23%; g20 best at K16, -4.52%). Exploratory reading: with more candidates the model's choice matters more, so its errors cost more.
- **Feature importance (GBDT, gain share):** the three access counts give 69% of the gain (count_w15 28.4%, count_w5 26.9%, count_w1 14.1%), then age 11.6%. size and miss_cost give about 0, as expected with object-count capacity.
- **Run failures (P2), none dropped:**
  - Two crashes: BrokenProcessPool with 6 workers, and MemoryError with 4.
  - One stop with exit code 4 and no traceback; cause unknown, possibly the laptop sleeping.
  - Each time the run was resumed; finished jobs are skipped by design and all 312 jobs are present.
  - The owner set sleep on AC to "never" on 2026-12-14.
- **Cost for Unit 8B.** The p99 decision time in Python is above 100 µs, and the feature state grows with every key ever seen. The Go version needs a bounded feature store (for example, drop keys not seen in 15W).

## Verdict
UNIT PASSED WITH NOTES. Every Unit 8A exit item is done except the optional sequence model (not built, D-110). The H1 answer is negative, with the pool incomplete and object-count capacity only. Owner understanding is not tested by this verdict; the study bank is Claude-written (A9 d).

## Unresolved problems
1. R2 and R3 not prepared: the pool is 9 of 11 (D-110).
2. Byte-capacity measures of 13.4 not run (D-114).
3. Cause of the exit-4 stop is unknown (D-115).
4. FeatureState is unbounded in memory (keys dropped only on DELETE).
5. Carried from Unit 7: R1 size differences (D-106); no miss_cost in telemetry; the reference LRU for row sampling (D-105); DEBT D-043/D-044/D-070; delayed-hit literature (D-095); Windows port refusals (D-092); cmd/hello still present.
