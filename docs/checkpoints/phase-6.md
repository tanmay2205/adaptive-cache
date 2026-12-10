# CHECKPOINT: Unit 6 (server, fake backend, load generator), blueprint Phase 6
Date: 2026-12-10
Checkpoint commit: the commit that adds this file; tag phase-6 on it.
Approval: owner in chat 2026-12-09, "pushed, start Unit 6"; choices "Download one R1 cluster", "16 shards", "HdrHistogram lib, own singleflight" (D-082), "Yes, download it" (D-083), "Full protocol, 8 in parallel" (D-088), "Report as failing, explained" (D-091).

## Implementation summary
1. cmd/backend: fake database, per-key cost classes 5/20/100 ms (FNV-1a mod 3) with +-jitter, deterministic values, /stats (D-084).
2. cmd/node: HTTP GET/PUT/DELETE on /v1/kv/{key}, X-Cache HIT/MISS, read-through miss path through our own singleflight, /metrics (hits, misses, evictions, backend calls, shared misses, busy CPU seconds, heap bytes), /admin/reset (D-085, D-087).
3. cmd/loadgen: replay (in order), open loop (fixed schedule, latency from scheduled start), closed loop; warm-up; HdrHistogram per worker, merged; Results CSV row (D-086). internal/clock: QueryPerformanceCounter on Windows because Go's clock steps ~0.5 ms here (D-087).
4. Harnesses: sim/experiments/agreement.py (parallel, resumable, port retry), latency.py (resumable), latency_simcheck.py (D-088, D-089, D-092, D-094).
5. R1 Twitter cluster45 downloaded and sampled (2^-6: 3.42M requests, 1.02M objects; D-088).

## Commands executed and actual results [RAN-CC]
- go vet ./...: clean (docs/evidence/unit6/final_vet.txt). go test -race -count=1 ./...: all packages ok (final_go_test_race.txt).
- python -m pytest sim/tests: 237 passed (final_pytest.txt).
- Stampede and open/closed-loop tests: final_stampede_openloop.txt.
- Agreement: results/unit6/agreement*.{csv,txt}. Latency: results/unit6/latency*.{csv,txt}. Environment refreshed before each latency run (results/ENVIRONMENT.md). The latency baseline was run twice: the first run (latency_v1_*, superseded) had a 0.35 ms client floor and the read-through overwrite race (review D-096); both fixed (D-097) and rerun (D-098, latency_v2_*); then the CPU metric was fixed (D-099) and the baseline run a third time (D-100), which is the reported run.

## EXIT CRITERIA TABLE (workflow protocol Unit 6; blueprint Phase 6 exit)
| # | Criterion | Status | Evidence |
|---|---|---|---|
| 1 | Node, backend, loadgen built as scoped (open/closed loop, HdrHistogram, Results CSV, /metrics, per-class latency, singleflight) | PASS | code above; tests per package |
| 2 | Simulator vs server hit ratio within protocol 11.2 (0.5 pp, mean of 5 reps, 3 traces incl. 1 real, 1/10/40%, all deterministic policies) | PASS WITH 2 EXPLAINED FAILURES | 43/45 cells within; R1 LFU 1% (+4.87) and 10% (+1.60) outside, reproduced exactly by a 16-shard simulation (D-090), reported as failing per owner (D-091) |
| 3 | Stampede test: N backend calls -> 1 | PASS | 50 concurrent misses: 1 call with singleflight, 50 without |
| 4 | Repeat-run stability | PASS | agreement: identical hit counts in all 5 reps of all 45 cells; latency (third run, D-100): largest max-min spread over 5 reps in any cell 0.03 pp hit ratio, 0.45 ms p95; node CPU spread up to 42 points (noisy, see criterion 6) (computed from latency_summary.csv) |
| 5 | Baseline experiments: LRU/LFU/SIEVE/S3-FIFO on three workloads through the full server path, p50/p95/p99, hit ratios compared with the simulator | PASS WITH NOTE | results/unit6/README.md (third run, D-100); W1/W4 within 0.05 pp of the simulator; R1 19.9-23.0 pp lower, explained by delayed hits (D-095); p95 102.9-106.5 ms, backend-bound |
| 6 | Measurement discipline: warm-up excluded, fixed duration, fixed seed, node CPU/memory recorded | PASS WITH NOTE | warm-up 10%; fixed request count at fixed rate (~100 s per run); traces deterministic but backend jitter is unseeded (D-095); mem_mb is Go live heap; node CPU now the OS count of process CPU time (D-099, after the Go runtime estimate was shown not valid, D-098): 17.8-67.3% of one core, too noisy between repetitions to compare policies (D-100) |
| 7 | Record: why open-loop, why singleflight, environment spec | PASS | below; results/ENVIRONMENT.md |
| 8 | Optional Redis reference | NOT DONE (optional) | not attempted |

## Record
- **Why open-loop:** a closed-loop client stops sending while the server is slow, so it records one slow request instead of the queue that real users would form (coordinated omission). Our test: one 300 ms stall in 2,000 requests gives closed-loop p95 0.34 ms and open-loop p95 219.4 ms (test run, R-604).
- **Why singleflight:** a popular key that misses would send every concurrent request to the slow backend (stampede). Singleflight lets one request fetch and the rest wait for it: 50 calls became 1 (R-603).
- **Environment spec:** results/ENVIRONMENT.md (Ryzen 7 7840HS, 16 threads, 15.3 GiB, Windows 11, Go 1.27.2, Python 3.13.7), machine state recorded at 00:47, 01:12 and 11:33 and 14:19 (before the second and third latency runs) on 2026-12-10. Load generator, node and backend share the machine.

## Verdict
UNIT PASSED WITH NOTES: criterion 2 has two explained failing cells (owner decision D-091); criterion 5 has a note (R1 delayed hits); criterion 6 has notes (unseeded jitter; node CPU recorded validly but noisy, D-100). Owner understanding is not tested by this verdict; the study bank is Claude-written (A9 d).

## Unresolved problems
1. Delayed hits (D-095): on real traffic with slow misses, 21-28 pp of R1 hit ratio is lost while fetches are in flight. Relevant to cost-aware prefetching later; no literature on it is in REFERENCES.md yet (open search item; nothing cited).
2. LFU is sensitive to sharding on R1 (D-090); any later LFU-based comparison on the server must state the shard count.
3. Windows port refusals (D-092, D-094): handled by retry; cause unconfirmed.
4. Backend jitter unseeded; latency numbers come from one laptop with shared CPU; the open-loop client adds about 0.05 ms per request (worker hand-off, D-097) and keeps one CPU busy while it waits.
7. Node CPU: the Go runtime estimate was not valid (D-098); replaced by the OS count (D-099). In the third run it varies by up to 42 points between repetitions of one cell, cause unknown (D-100).
8. Review fixes after the checkpoint: open-loop floor and read-through overwrite race (D-096, D-097); the race had lowered R1 LFU's hit ratio in the first latency run by about 8 pp (D-098).
5. cmd/hello still present (STATE open item).
6. Carried: DEBT D-043/D-044/D-070; byte capacity and Belady-size in Phase 14 (D-069); CRLF warnings harmless.
