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

This is the third run (D-100). ENVIRONMENT.md refreshed at 14:19 on 2026-12-10, just before it. Earlier runs are kept and superseded:
- latency_v1_* (first run): p50s include a 0.35 ms client floor, and R1 hit ratios include the read-through overwrite race (D-096, D-097, D-098).
- latency_v2_* (second run, after the D-097 fixes): hit ratios and latencies equal this run's (within 0.01 pp and 0.13 ms in medians), but its cpu_pct is the Go runtime estimate, shown not valid (D-098).
This run's cpu_pct is the node process's CPU time as counted by the OS (D-099).

| File | Content |
|---|---|
| latency_raw.csv | 60 rows, Results schema (errors=0 in all 60) |
| latency_summary.csv | median / min / max over the 5 repetitions per workload x policy (protocol 10) |
| latency_simcheck.csv | simulator hit ratio on the same prefix and capacity, next to the server median |
| latency_run_progress.txt, latency_raw.csv.log | progress and process logs |
| latency_v1_*, latency_v2_* | earlier runs, SUPERSEDED (kept for the record) |

Results [RAN-CC] (medians over 5 repetitions; latency in ms; node CPU in % of one core, median with min-max):

| Workload | Policy | Hit ratio | p50 | p95 | p99 | Node CPU % |
|---|---|---|---|---|---|---|
| R1 | LRU | 0.336 | 2.95 | 104.3 | 109.2 | 37.8 (22.6-52.9) |
| R1 | S3-FIFO | 0.335 | 3.61 | 104.3 | 109.1 | 38.2 (21.9-45.6) |
| R1 | LFU | 0.324 | 4.44 | 104.4 | 109.2 | 38.0 (23.0-41.8) |
| R1 | SIEVE | 0.323 | 4.44 | 104.4 | 109.3 | 28.2 (22.0-39.9) |
| W1 | S3-FIFO | 0.595 | 0.157 | 102.9 | 108.9 | 23.1 (17.8-59.8) |
| W1 | LFU | 0.594 | 0.154 | 102.9 | 108.9 | 38.4 (19.2-40.0) |
| W1 | SIEVE | 0.594 | 0.156 | 103.0 | 108.9 | 31.0 (19.4-47.9) |
| W1 | LRU | 0.550 | 0.163 | 103.8 | 109.1 | 37.1 (18.3-45.5) |
| W4 | LFU | 0.235 | 18.40 | 106.4 | 109.6 | 32.9 (26.8-67.3) |
| W4 | SIEVE | 0.234 | 18.42 | 106.4 | 109.6 | 57.5 (33.3-58.7) |
| W4 | S3-FIFO | 0.232 | 18.46 | 106.5 | 109.6 | 41.8 (27.6-63.9) |
| W4 | LRU | 0.227 | 18.53 | 106.5 | 109.7 | 41.9 (32.9-52.9) |

Reading:
1. The target rate was held: median throughput 1,997.6-1,997.8 requests/s in every cell; 0 failed requests.
2. p95 and p99 are set by the slowest backend class (100 ms +-10%): median p95 102.9-106.5 ms and median p99 108.9-109.7 ms in all 12 cells. Within a workload, policies differ by at most 0.9 ms in median p95 (R1 0.06, W1 0.90, W4 0.06). Largest single p99: 109.9 ms.
3. p50 follows the hit ratio. On W1 (55-60% hits) the median is a hit: 0.154-0.163 ms, of which about 0.05 ms is client overhead (D-097). On W4 the median is a miss on a fast class (about 18.4-18.5 ms). On R1 the share of fast answers is close to 50%, so p50 (2.9-4.4 ms) sits on the jump between fast and slow answers.
4. Hit ratios agree with the simulator on W1 and W4 (within 0.05 pp, latency_simcheck.csv) but are 19.9-23.0 pp lower on R1. Cause (D-095): delayed hits. R1 repeats keys within milliseconds; while a miss waits 5-100 ms for the backend, further GETs of that key also miss. An LRU simulation with delayed fills gives 0.336 on R1 (server LRU 0.336) and changes W1/W4 by <= 0.02 pp (docs/evidence/unit6/delayed_hits_lru.txt).
5. Node CPU (OS count of the node process's CPU time over the run's wall time) is 17.8-67.3% of one core across all 60 runs, cell medians 23.1-57.5%. It varies more between repetitions of one cell (up to 42 points, W1 S3-FIFO 17.8-59.8) than between policies, and shows no trend over repetition order (repetition medians 31.8-41.6%). So no CPU difference between policies can be claimed from this run. The cause of the spread is not known (the node shares the machine with the spinning load generator and the backend). mem_mb is Go live heap objects, not process memory.
6. Repeat-run spread (max - min over 5 repetitions, any cell): hit ratio 0.03 pp, p95 0.45 ms.
7. The R1 hit ratios differ from the first run because of the read-through race fix, not the client: a 2x2 diagnostic (old/new node x old/new client, R1 LFU) gave 0.241/0.234 with the old node and 0.316/0.323 with the new node (D-098, docs/evidence/unit6/rerun_diagnose.txt). The agreement test is unaffected (sequential replay; regression cell identical, D-097).
