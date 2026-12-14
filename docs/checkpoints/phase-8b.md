# CHECKPOINT: Unit 8B (learned eviction, export and Go integration), blueprint Phase 8 second half
Date: 2026-12-15
Checkpoint commit: the commit that adds this file (tag only after owner review).
Approval: owner in chat 2026-12-14, "pushed, start Unit 8B" (push and tag phase-8a checked on the remote). Owner choices:
- D-116: "Shared counter", "Both primaries", "Bench + node run".
- D-117: "Optional interface".
- D-118: "Use Docker, download the image".

## Implementation summary
1. **ml/export.py: the model file.** It writes the two primaries to frozen model JSON, format `adaptive-cache-model/1`. There are 18 files in results/unit8b/models: 2 models x R1, W1_zipf_a1.0 and W4 x 1%, 10% and 40%.
   - An LR file holds its weights and bias.
   - A GBDT file holds its trees as flat arrays.
   - Every file also holds the feature list, K, the window, switch_at, where it was trained, and a content hash.
   - ml/train.py now exposes the fitted parameters (inc 1).
2. **cache/internal/model: loader and evaluator.** It is plain Go: no cgo, no Python at runtime.
   - It refuses a wrong format, a mismatched feature list, a wrong weight count or a malformed tree.
   - It scores one feature row (inc 2).
3. **cache/internal/model: features.go.** The Go version of ml.features.FeatureState, the 12 features computed from the past only (inc 3).
4. **cache/internal/policy/learned: the Go learned policy.**
   - It implements policy.Policy, policy.Scorer and policy.ByteObserver.
   - Time is one request counter shared by the shards (D-116). It runs S3-FIFO until switch_at, then samples K keys of its shard with a seeded random number generator and evicts the lowest keep score.
   - The store gives it each value's byte length through the new optional ByteObserver (D-117).
   - The model file is loaded once at start (inc 4; Scorer added at the end of the unit).
5. **The node and the agreement harness.**
   - The node accepts `node -policy Learned -model FILE -seed N`.
   - sim/experiments/agreement.py runs learned policies. The node and the simulator load the same frozen file. The simulator value is the mean of seeds 1-5; node repetition r uses seed r (inc 5).
6. **Cost code.** cache/internal/policy/learned/bench_test.go has Go benchmarks for one model call, one eviction decision, and one request against S3-FIFO. The new `--interleave` option alternates policies in timing runs (inc 6).

## Commands executed and actual results [RAN-CC]
- Tests (2026-12-15, after the last code change):
  - `go vet ./... && go test -count=1 ./...`: all packages ok (docs/evidence/unit8b/final_go_test.txt).
  - Race tests in Docker golang:1.27 (D-118): all packages ok (final_race_docker.txt).
  - `python -m pytest`: 331 passed (final_pytest.txt).
- **Export round trip:** the file score equals the trained score, difference 0 on 10,000 test rows, for all 18 files (results/unit8b/export_output.txt).
- **Go = Python (blueprint equality test):** TestEqualityWithPython checks all 18 models on 10,000 test-segment rows each, plus 200 threshold-edge rows for each tree model. The largest relative difference is 1.78e-15, against a tolerance of 1e-9 (docs/evidence/unit8b/inc2_model_go_test.txt).
- **Feature parity, Go against Python:** exact on 23,997 rows (synthetic) and 15,997 rows (R1 prefix) (inc3_features_go_test.txt).
- **System vs simulator:** results/unit8b/agreement.csv. All 18 cells are within 0.5 pp (see below).
- **Go cost:** results/unit8b/go_bench_raw.txt, 5 repetitions. ENVIRONMENT.md was refreshed 2026-12-15 01:03 and the machine was otherwise idle.
- **Node throughput:** results/unit8b/throughput_raw.csv and throughput_summary.txt, 5 interleaved repetitions, one replay at a time.

## Simulator vs system (protocol 11.2; results/unit8b/agreement.csv)
Setup:
- Same setup as Unit 6: 16 shards, object-count capacity, in-order replay with 64 workers, 10% warm-up, 5 node repetitions.
- The simulator value is the mean over seeds 1-5. Both sides sample at random, so the check is statistical (A4).

| Trace | Size | LR sim | LR system | diff pp | GBDT sim | GBDT system | diff pp |
|---|---|---|---|---|---|---|---|
| R1 | 1% | 0.5718 | 0.5718 | -0.005 | 0.5721 | 0.5720 | -0.006 |
| R1 | 10% | 0.6255 | 0.6255 | -0.002 | 0.6314 | 0.6314 | +0.003 |
| R1 | 40% | 0.6720 | 0.6720 | +0.001 | 0.6763 | 0.6763 | -0.002 |
| W1_zipf_a1.0 | 1% | 0.5873 | 0.5872 | -0.010 | 0.5819 | 0.5818 | -0.005 |
| W1_zipf_a1.0 | 10% | 0.7307 | 0.7308 | +0.003 | 0.7279 | 0.7279 | -0.001 |
| W1_zipf_a1.0 | 40% | 0.8052 | 0.8052 | -0.006 | 0.8088 | 0.8088 | -0.002 |
| W4_scan | 1% | 0.1676 | 0.1678 | +0.016 | 0.1674 | 0.1673 | -0.003 |
| W4_scan | 10% | 0.7995 | 0.7995 | +0.000 | 0.7826 | 0.7826 | -0.003 |
| W4_scan | 40% | 0.6945 | 0.6943 | -0.021 | 0.7697 | 0.7696 | -0.005 |

Result:
- **18 of 18 cells pass** the 0.5 pp rule.
- The largest gap between the mean of the node runs and the simulator is 0.021 pp.
- The largest gap for any single repetition is 0.059 pp (W4 at 40%, LR).

For comparison, in Unit 6 two LFU cells failed because of sharding (D-090). The learned policy samples per shard in both the simulator and the system, so sharding does not separate them.

## Cost table (Go side; protocol 13.6 H4, preliminary)
Measured on the owner's machine (results/ENVIRONMENT.md), 5 repetitions each. Values below are ranges over the 5 repetitions.

| Measure | LR (lr-l3-K16) | GBDT (g20-l3-K8) | S3-FIFO | Source |
|---|---|---|---|---|
| Model file (JSON, W1 10%) | 1,346 B | 22,385 B | none | results/unit8b/models |
| One model call (one row) | 0.12-0.13 µs | 0.14-0.15 µs | none | BenchmarkScore |
| Eviction decision, 1,000 keys in the shard | 3.8-4.0 µs | 1.8-1.9 µs | none | BenchmarkVictim |
| Eviction decision, 100,000 keys in the shard | 10.9-11.2 µs | 5.5-5.5 µs | none | BenchmarkVictim |
| One request in process (16-shard store, GET then SET on a miss) | 7.2-7.5 µs | 4.5-5.6 µs | 1.4-1.6 µs | BenchmarkRequest |
| Node throughput, W1 10%, mean of 5 (req/s) | 6,779.5 | 6,816.2 | 6,929.5 | throughput_summary.txt |
| Throughput loss vs S3-FIFO | 2.17% | 1.64% | none | same |
| Node p99 latency, mean of 5 | 0.343 ms | 0.336 ms | 0.330 ms | same |
| Node memory (mem_mb column), range over 5 runs | 96-152 MB | 100-148 MB | 22-40 MB | throughput_raw.csv |

### H4: written answer (preliminary; the full E3 block is in Phase 14)
**Within the limits** on this machine and setup:
- **Decision time:** at most 11.2 µs per eviction decision, against the limit of 100 µs per decision.
- **Throughput:** 1.6-2.2% loss against S3-FIFO in the node, against the limit of at most 5%.

Limits of this answer:
1. **The throughput number understates the in-process cost.** In process, a request costs 3-5 times S3-FIFO's. The node loses only about 2% because HTTP on the loopback and the load generator, all on the same machine, dominate the time per request. A faster front end would show more of the difference.
2. **One cell only.** Throughput was measured on W1 at 10% only.
3. **Memory is not bounded.** The learned node used 96-152 MB against 22-40 MB for S3-FIFO. The feature state keeps every key ever seen, as the simulator does (D-116); protocol 13.6 sets no memory limit.
4. **The cost buys nothing yet.** H1 is negative (Unit 8A). In the node, on W1 at 10%, the learned policies again hit less than S3-FIFO: 0.7308 (LR) and 0.7279 (GBDT) against 0.7341.

The Python simulator took 52-83 µs per decision (R-807). The Go decision is 5-40 times faster.

## Why plain-code export (record item; D-119)
The model is written as data, and Go evaluates it with a short plain loop. The alternatives were:
- calling Python at runtime;
- linking LightGBM's C library through cgo;
- ONNX.

The reasons for plain code:
1. **No runtime dependency.** The node stays one static Go binary with no Python and no cgo, which also keeps the Docker and race builds simple.
2. **Small and fast enough.** An LR score is one dot product and a 20-tree depth-3 model is at most 60 comparisons. A plain loop measured 0.12-0.15 µs per call.
3. **Checkable.** Go and Python agree to 1.78e-15 on 10,000+ rows per model, and the loader refuses a file whose feature list differs. A wrong file fails loudly instead of silently scoring garbage.

The price: only these two model types are supported, and a new type needs new Go code and a new equality test.

## EXIT CRITERIA TABLE (workflow protocol Unit 8B; blueprint Phase 8 Go side)
| # | Criterion | Status | Evidence |
|---|---|---|---|
| 1 | Exporter: weights or tree dump to the model JSON | PASS | ml/export.py, ml/tests/test_export.py, 18 files |
| 2 | Go loader evaluates with plain code (no cgo); rejects mismatched feature lists | PASS | cache/internal/model/model.go; TestRefusesBadFiles |
| 3 | Go prediction equals Python on 10,000 sample rows within floating-point tolerance | PASS | TestEqualityWithPython, 18 models, max relative difference 1.78e-15 |
| 4 | `internal/policy/learned` implements Policy and Scorer; sampled eviction; model loaded at start; no Python at runtime | PASS | learned.go; learned_test.go (6 tests, including TestScorerRanksOlderKeyLower); race tests in Docker |
| 5 | Go system with learned eviction on the Phase 6 workloads; simulator vs system miss ratios | PASS | agreement.csv, 18 of 18 within 0.5 pp |
| 6 | Cost table filled in (microsecond cost in Go) | PASS (preliminary H4) | go_bench_raw.txt, throughput_summary.txt, 5 repetitions, ENVIRONMENT refreshed |
| 7 | Conclusions: where learning helped, did nothing or hurt | PASS (from 8A) | phase-8a.md table. The system reproduces the simulator, so the 8A table carries over to the system for these 9 cells |
| 8 | Record: why plain-code export; cost numbers | PASS | sections above; D-119 |
| 9 | Benchmark run by the owner (Validate) | DONE BY CLAUDE (A9 c) | Claude ran it on the owner's machine in a Claude Code session, as in Unit 8A |

## Notes the owner must see
- **The Go policy is faithful, not better.** It reproduces the simulator, so it inherits H1's negative answer. On these traces it costs CPU and memory and gives a lower hit ratio than S3-FIFO. Phase 9 (the guard) is what makes running it safe.
- **Assumptions in the Go policy (D-116):**
  - DELETE requests and TTL expiry neither advance the clock nor forget a key's history. The agreement traces have no DELETE and run without TTL, so this was not tested against the simulator.
  - miss_cost is fed as the constant 1.0. All 18 models give it weight 0.
- **Memory grows with every key ever seen.** This is the unbounded feature state carried from 8A. It matched the simulator here, but a long-running node needs a bound. That change must be made in both the simulator and Go, together with retraining.
- **Decision time rises with shard size:** 3.8 µs at 1,000 keys and 11.2 µs at 100,000 keys for LR. Exploratory reading: the hash-map lookups for the K rows miss the CPU cache more in a bigger map. Not investigated.
- **The Windows race detector stopped working** (ThreadSanitizer error 87). Race tests now run in Docker (D-118); the cause on Windows is unknown.
- **Scorer was added at the end of the unit.** The blueprint lists it; it was missed in inc 4 and added before this checkpoint. It ignores the wall-clock argument and uses the request counter.

## Verdict
UNIT PASSED WITH NOTES. Every Unit 8B scope and exit item is done. The H4 check is preliminary: one cell, one machine, and the front end dominates the node throughput. Owner understanding is not tested by this verdict; the study bank is Claude-written (A9 d).

## Unresolved problems
1. The feature state is unbounded in the simulator and in Go.
2. Windows `-race` fails; Docker is the workaround (D-118).
3. DELETE and TTL behaviour of the Go policy is not compared with the simulator.
4. H4 is only preliminary: one throughput cell, no byte-capacity mode, no open-loop latency. The full E3 block is in Phase 14.
5. Carried from 8A: R2 and R3 not prepared; byte-capacity E2 measures not run; cause of the exit-4 stop unknown (D-114, D-115).
6. Carried from earlier units: D-043/D-044/D-070 debt, D-092 port refusals, D-095 delayed hits, cmd/hello still present.
