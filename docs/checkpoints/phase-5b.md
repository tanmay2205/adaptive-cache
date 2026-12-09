# CHECKPOINT: Unit 5B (Go engine part B), blueprint Phase 5 second half
Date: 2026-12-09
Checkpoint commit: the commit that adds this file; tag phase-5b on it.
Approval: owner in chat 2026-12-09, "pushed, start Unit 5B" (D-076); hotspot choices "Lock-free hit path" then "Revert, try 256 shards".

## Implementation summary
1. Go LFU (O(1) count nodes, LRU tie-break per A4) and SIEVE (Algorithm 1) (D-076).
2. Go S3-FIFO (libCacheSim S3FIFOv0, as the simulator, D-062), policy registry, store option NewPolicy(capacity) (D-077).
3. Golden test: sim/experiments/golden.py writes 4 short traces with the simulator's exact outcomes; cache/internal/store/golden_test.go replays them (1 shard, no TTL, object-count capacity) (D-078).
4. Micro-benchmarks at 1/8/64 goroutines, mutex and CPU profiles, two hotspot attempts, bottleneck analysis docs/bottleneck-5b.md (D-079, D-080).

## Commands executed and actual results [RAN-CC]
- go vet ./...: clean; gofmt -l internal: none.
- go test -race -count=1 -v ./...: 47 top-level tests pass, 0 fail; golden 60 of 60 cells exact (docs/evidence/unit5b/final_go_test_race.txt); -count=5 all ok (final_go_test_race_x5.txt).
- python -m pytest sim/tests: 237 passed (final_pytest.txt), including test_golden.py (committed golden files equal the simulator's output).
- Benchmarks: results/bench/ (README lists every file); environment refreshed before each run.

## EXIT CRITERIA TABLE (workflow protocol Unit 5B; blueprint Phase 5 exit)
| # | Criterion | Status | Evidence |
|---|---|---|---|
| 1 | LFU, SIEVE, S3-FIFO in Go | PASS | cache/internal/policy; hand traces shared with the simulator |
| 2 | Golden test: exact for FIFO/LRU/LFU, close for SIEVE/S3-FIFO | PASS (exact for all 5) | 60/60 cells; negative control detects a wrong policy |
| 3 | go test -race clean | PASS | final_go_test_race_x5.txt |
| 4 | testing.B at 1/8/64 goroutines, run on the owner's machine | PASS | results/bench/5b_before.txt and later files, 5 repetitions each |
| 5 | pprof; top contention hotspot found and fixed; before/after numbers | PASS WITH NOTE | hotspot = shard locks (95% of lock wait). Fix 1 (read-lock hits) measured 19-40% slower and was reverted (negative result, D-079). Fix 2 (256 shards) +22-28% at 64 goroutines, lock wait per op -28% (D-080) |
| 6 | Throughput scales with goroutines, not collapsing | PASS (sharded) | 64 shards: ~5-6x from 1 to 64 goroutines; 1 shard collapses, as expected |
| 7 | Bottleneck analysis written | PASS | docs/bottleneck-5b.md |

## Record (workflow protocol asks for these)
- **Contention story:** profile said Get's exclusive lock was the hotspot. The obvious fix (read lock for hits) was correct but slower, because about a third of operations write and an RWMutex makes writers and readers hand off expensively. An interleaved A/B with an unchanged control (LRU) was needed to see it, since separate runs drifted about 15%. Spreading load over more locks (256 shards) gave +22-28% at 64 goroutines for a hit-ratio cost of at most 0.1 points.
- **Golden-test design:** A4 conditions (1 shard, no TTL, object-count capacity, deterministic policies); expected outcomes generated from the simulator, not hand-written; files byte-reproducible and checked by a Python test so they cannot go stale; Go compares every request's hit/miss and evicted keys, reports the first difference; a negative control proves the comparison can fail.

## Verdict
UNIT PASSED, with the note on criterion 5 (the first fix failed and is reported). Owner understanding is not tested by this verdict; the study bank is Claude-written (A9 d). Check questions of Units 1 and 4 remain DEBT.

## Unresolved problems
1. Store default stays 64 shards; 256 recommended for the Phase 6 server configuration (owner decides there).
2. Benchmark limitation: goroutines start close together in the key stream at 8 goroutines (hit ratio 90-96% vs 75-81%); fix in the Unit 6 load generator.
3. Per-shard vs global policy effect on hit ratio measured only inside the micro-benchmark (<= 0.1 points, 64 vs 256 shards); the simulator-vs-server agreement (protocol 11.2) is Unit 6.
4. Carried: Unit 2 real traces; DEBT D-043/D-044/D-070; byte capacity and Belady-size in Phase 14 (D-069); CRLF warnings (core.autocrlf=true), harmless so far.
