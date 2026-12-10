# CHECKPOINT: Unit 7 (telemetry and dataset pipeline), blueprint Phase 7
Date: 2026-12-10
Checkpoint commit: the commit that adds this file (tag only after owner review).
Approval: owner in chat 2026-12-10, "pushed, start Unit 7"; choices "Build Belady-size now" and "Python on telemetry" (D-102).

## Implementation summary
1. cache/internal/telemetry: non-blocking event logger. A buffered channel feeds one writer goroutine, which writes CSV in the blueprint 3.4 event format. A full buffer drops the event and counts it; written + dropped = logged (inc 1).
2. Node hook: `-telemetry FILE`, `-telemetry-buffer`, `-node-id`. GET/PUT/DELETE each log one event, and /metrics reports TelemetryWritten and TelemetryDropped. loadgen sends the trace session as X-Session-Id. Telemetry is off by default (inc 2).
3. ml/features.py: 12 per-key features computed from the past only, with request-count windows W, 5W and 15W (W = H, D-102). FEATURE_SPEC gives the leakage reason for each feature (inc 3).
4. sim/policies/belady_size.py: Belady-size (protocol 12.3), built early by owner choice (D-102). ml/labels.py: L1, L2 (relaxed-Belady, protocol 12.4) and L3, computed inside each segment (D-103). The simulator runner gained an optional `before_request(t)` hook (inc 4).
5. ml/dataset.py: 50/20/30 time split, a reference LRU at the protocol 8 capacity, sampled eviction moments with up to 8 cached candidates as rows. H, B and the sampling rate come from the training segment only. Each dataset gets a manifest (D-105, inc 5). Six datasets are built: R1, W1 and W4 at 1% and 10% (D-107).
6. ml/parity.py: the online vs offline feature parity check (D-106, inc 6). ml/leakage_audit.py writes docs/leakage-audit.md.

## Commands executed and actual results [RAN-CC]
- go vet ./...: clean (docs/evidence/unit7/final_vet.txt).
- go test -race -count=1 ./...: all packages ok (final_go_test_race.txt).
- python -m pytest: 281 passed (final_pytest.txt).
- Parity: results/unit7/parity_R1.json, parity_W1.json.
- Datasets: docs/evidence/unit7/inc5_dataset_build.txt; manifests in results/unit7/datasets/.
- L2 coverage: docs/evidence/unit7/l2_coverage.txt.

## EXIT CRITERIA TABLE (blueprint Phase 7 exit; workflow protocol Unit 7 validate)
| # | Criterion | Status | Evidence |
|---|---|---|---|
| 1 | Time-split test passes (no training row later than any test row) | PASS | ml/tests/test_dataset.py::test_time_split_no_training_row_after_any_test_row (3 seeds); also test_training_side_does_not_depend_on_later_segments: rewriting every request from the validation start leaves H, B and all training rows unchanged |
| 2 | Online vs offline feature values match on a replayed trace (within rounding) | PASS ON W1; PASS WITH NOTE ON R1 | 100,000 requests replayed in order, 0 drops, 0 order mismatches. W1: 0 mismatches in 499,990 checks. R1: 10 of 11 features match exactly; `size` differs in 353 checks. All of those come from 68 GET hits that served a stored value whose size differs from the trace row (R1 records different sizes for one key). miss_cost is not comparable (no cost column in telemetry). D-106 |
| 3 | Logger drops (does not block) under overload; drop counter works | PASS | inc1: 10,000 Log calls with a stuck writer returned in under 5 ms with most dropped, and written + dropped = 10,000. inc2: with a stuck telemetry file, 300 node requests were all answered (295 events dropped, counted in /metrics) |
| 4 | Scope: logger, offline features/labels L1, L2 (A1 rule), L3, time split, leakage tests, dataset versioning, parity check | PASS | items 1-6 above; manifests with version hash, trace content hash, split points, seeds, H, B and rate |
| 5 | Record: leakage audit table | PASS | docs/leakage-audit.md (generated from the feature spec) |

## Notes the owner must see
- **L2 boundary often missing (D-104, corrected by D-107).** At protocol 8 capacity, protocol 12.4 gives no L2 boundary in 16 of 39 cells (13 traces x 1/10/40%): every 40% cell, plus W4, W5 and R1 at 10%. Belady-size always finds a cached object with no future request, so no eviction is recorded. Where B exists, B/capacity is 1.2-27.6. L2 is the protocol's main label for E2. Keeping the rule means E2 has no L2 arm in those cells. A different rule (for example a low percentile of all eviction distances) would be a DEVIATION from protocol-v1. **Owner decided (D-109): keep the rule; those cells have no L2 label.**
- **Belady-size built in Unit 7, not Phase 14** (owner, D-102). The byte-capacity E1 runs stay in Phase 14. In object-count mode it ranks exactly like OPT.
- **Very long feature windows at larger sizes.** W = H (ASSUMPTION, D-102), and H grows with capacity: at 10% it is 89,397 (W1), 102,353 (W4) and 255,199 (R1) requests. So count_w15 covers more than the whole training segment there. Not changed; worth checking when features are judged in Phase 8.
- Positive-label shares in the training rows (manifests): L1 0.089-0.403, L2 0.196-0.388 where it exists.

## Verdict
UNIT PASSED WITH NOTES: criterion 2 has a note on R1 (`size` follows the stored value online). The owner kept the L2 rule (D-109). Owner understanding is not tested by this verdict; the study bank is Claude-written (A9 d).

## Unresolved problems
1. L2 coverage (above): rule kept (D-109); Phase 8 reports L2 only where B exists.
2. R1 records different sizes for one key; online `size` is the stored value's size and depends on cache state (D-106).
3. miss_cost is not in the telemetry format (blueprint 3.4), so it cannot be checked online.
4. Reference cache for row sampling is LRU (ASSUMPTION, D-105); Phase 8 may want rows from the learned policy's own cache.
5. Carried: DEBT D-043/D-044/D-070; delayed hits literature (D-095); Windows port refusals (D-092); cmd/hello still present.
