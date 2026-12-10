# Unit 6 results

## Agreement test (protocol 11.2; plan D-088, fixed before results)
Server (Go node, 16 shards, object-count capacity, no TTL sweep, backend 0 ms) replayed in trace order by `loadgen -mode replay`, warm-up 10%, 5 repetitions per cell, versus the Python simulator on the same trace and capacity. 3 traces (R1 cluster45 sampled 2^-6 = real; W1 Zipf 1.0; W4 scan) x sizes 1/10/40% x FIFO, LRU, LFU, SIEVE, S3-FIFO = 45 cells, 225 replays (8 run side by side; owner choice).

| File | Content |
|---|---|
| agreement_raw.csv | one Results-schema row per replay (latency/throughput columns not used: 8 replays shared the machine) |
| agreement.csv | per cell: simulator hit ratio, server mean/min/max, difference, pass flag |
| agreement_compare_output.txt | console output of `python -m sim.experiments.agreement compare ...` |
| agreement_stability.txt | repeat-run spread and exact hit counts across repetitions |
| agreement_run_progress.txt, agreement_raw.csv.log | run progress and process logs (include the aborted first attempt, D-092) |

Result [RAN-CC]: 43 of 45 cells within 0.5 pp. Outside: R1 LFU at 1% (+4.871 pp) and 10% (+1.595 pp); shown to be LFU's behaviour under 16 shards (a 16-shard simulation equals the server to 4 decimals, D-090); reported as failing, explained (owner, D-091). Largest difference among the other 43 cells: 0.144 pp (W1 SIEVE 1%). Repeat-run stability: hit counts identical in all 5 repetitions of every cell.

## Baseline latency (blueprint Phase 6; settings D-089, fixed before running)
Open loop at 2,000 requests/s, 512 workers, first 200,000 requests of each agreement trace, warm-up 10%, capacity 10% of the prefix's unique objects (object count), 16 shards, backend classes 5/20/100 ms with +-10% jitter, LRU/LFU/SIEVE/S3-FIFO, 5 repetitions (repetition loop outermost), one run at a time. Load generator, node and backend share the 16-thread laptop (blueprint pitfall; noted, not avoided).

This is the second run (D-098), made after the review fixes of D-097: the open-loop client now spins for the last 2 ms before each send (client floor about 0.05 ms instead of about 0.35 ms) and the node no longer lets an in-flight fetch overwrite a concurrent PUT/DELETE. ENVIRONMENT.md refreshed at 11:33 on 2026-12-10, just before the run. The first run is kept as latency_v1_* and is superseded (its p50s include the 0.35 ms client floor, and its R1 hit ratios include the overwrite race, see below).

| File | Content |
|---|---|
| latency_raw.csv | 60 rows, Results schema (errors=0 in all 60) |
| latency_summary.csv | median / min / max over the 5 repetitions per workload x policy (protocol 10) |
| latency_simcheck.csv | simulator hit ratio on the same prefix and capacity, next to the server median |
| latency_run_progress.txt, latency_raw.csv.log | progress and process logs |
| latency_v1_* | first run, SUPERSEDED (kept for the record, D-096/D-097) |

Results [RAN-CC] (medians over 5 repetitions; ms):

| Workload | Policy | Hit ratio | p50 | p95 | p99 |
|---|---|---|---|---|---|
| R1 | LRU | 0.336 | 3.06 | 104.3 | 109.3 |
| R1 | S3-FIFO | 0.335 | 3.57 | 104.3 | 109.2 |
| R1 | SIEVE | 0.324 | 4.43 | 104.4 | 109.2 |
| R1 | LFU | 0.323 | 4.44 | 104.4 | 109.2 |
| W1 | S3-FIFO | 0.595 | 0.155 | 103.0 | 108.9 |
| W1 | LFU | 0.594 | 0.157 | 102.9 | 108.9 |
| W1 | SIEVE | 0.594 | 0.156 | 102.9 | 108.9 |
| W1 | LRU | 0.550 | 0.164 | 103.8 | 109.1 |
| W4 | LFU | 0.235 | 18.42 | 106.4 | 109.6 |
| W4 | SIEVE | 0.234 | 18.43 | 106.4 | 109.6 |
| W4 | S3-FIFO | 0.232 | 18.48 | 106.5 | 109.7 |
| W4 | LRU | 0.227 | 18.54 | 106.5 | 109.6 |

Reading:
1. The target rate was held: median throughput 1,997.6-1,997.8 requests/s in every cell; 0 failed requests.
2. p95 and p99 are set by the slowest backend class (100 ms +-10%): median p95 102.9-106.5 ms and median p99 108.9-109.7 ms in all 12 cells. Within a workload, policies differ by at most 0.9 ms in median p95 (R1 0.06, W1 0.90, W4 0.06). Largest single p99: 109.8 ms.
3. p50 follows the hit ratio. On W1 (55-60% hits) the median is a hit: 0.155-0.164 ms, of which about 0.05 ms is client overhead (D-097). On W4 the median is a miss on a fast class (about 18.5 ms). On R1 the share of fast answers is close to 50%, so p50 (3.1-4.4 ms) sits on the jump between fast and slow answers.
4. Hit ratios agree with the simulator on W1 and W4 (within 0.05 pp, latency_simcheck.csv) but are 19.9-22.9 pp lower on R1. Cause (D-095): delayed hits. R1 repeats keys within milliseconds; while a miss waits 5-100 ms for the backend, further GETs of that key also miss. An LRU simulation with delayed fills gives 0.336 on R1 (server LRU now 0.336) and changes W1/W4 by <= 0.02 pp (docs/evidence/unit6/delayed_hits_lru.txt).
5. Change from the first run: on R1, LFU rose from 0.241 to 0.323 and SIEVE from 0.318 to 0.324; LRU fell from 0.342 to 0.336 and S3-FIFO from 0.337 to 0.335; W1/W4 hit ratios are unchanged. A 2x2 diagnostic (old/new node x old/new client, R1 LFU, one run each, docs/evidence/unit6/rerun_diagnose.txt) shows the node fix causes it: old node 0.241/0.234, new node 0.316/0.323 (old/new client). Mechanism (code reading, not measured separately): R1 has 17% SETs; in the old node a SET that arrived during a fetch was followed by the fetch's own store, and Store.Set on an existing key calls the policy's OnHit, so the key got an extra access (LFU count +1, SIEVE visited bit). D-096 said the race did not affect the Unit 6 numbers; that was wrong for the latency run (D-098). The agreement test is unaffected (in-order replay has no fetch in flight during a write; regression cell identical, D-097).
6. Repeat-run spread (max - min over 5 repetitions, any cell): hit ratio 0.24 pp, p95 0.38 ms.
7. cpu_pct is NOT a valid measure (D-098): it is the Go runtime's estimate (total minus idle). In the diagnostic it reads 2.7-3.1% with the old client and 67.5-71.3% with the new one, while the node's OS process CPU time was 23.4-36.6% in all four runs. The column is reported but must not be used; mem_mb is Go live heap, not process memory.
