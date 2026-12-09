# KEY RESULTS (confirmed numbers only)
Format: R-id | metric, workload, cache size | value | command | commit | evidence file | status SUPPORTED/WEAK/UNSUPPORTED

R-601 | sim-vs-server hit ratio agreement, R1/W1/W4 x 1/10/40% x 5 policies, 16 shards, in-order replay, 5 reps | 43 of 45 cells within 0.5 pp; R1 LFU 1% +4.871 pp and 10% +1.595 pp outside (sharding, D-090) | python -m sim.experiments.agreement run/compare | 6908f03 | results/unit6/agreement.csv | SUPPORTED (with 2 explained failures)
R-602 | repeat-run stability, same 45 cells | exact hit counts identical in all 5 reps of every cell | as R-601 | 6908f03 | results/unit6/agreement_stability.txt | SUPPORTED
R-603 | singleflight stampede, 50 concurrent misses on one key | backend calls 1 with singleflight, 50 without | go test -run Stampede ./internal/server | 39d7723 | docs/evidence/unit6/final_stampede_openloop.txt | SUPPORTED
R-604 | open vs closed loop under one 300 ms stall, 2,000 requests | p95 closed 0.34 ms vs open 219.4 ms (test run; not a performance claim) | go test -run OpenLoop ./internal/loadgen | 39d7723 | docs/evidence/unit6/final_stampede_openloop.txt | SUPPORTED
R-605 | latency p95/p99, open loop 2,000 req/s, 3 workloads x 4 policies, 10% size, backend 5/20/100 ms | p95 103.4-106.9 ms, p99 109.4-110.1 ms (medians) in all cells (backend-bound); policies within 0.9 ms median p95 per workload | python -m sim.experiments.latency | 39d7723 | results/unit6/latency_summary.csv | SUPPORTED (one machine, shared CPU)
R-606 | delayed-hit loss, R1 200k prefix, LRU, 2,000 req/s | server hit ratio 0.342 vs simulator 0.556; delayed-fill simulation 0.336 | docs/evidence/unit6/delayed_hits_sim.py | 39d7723 | docs/evidence/unit6/delayed_hits_lru.txt | SUPPORTED
