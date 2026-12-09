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
Open loop at 2,000 requests/s, 512 workers, first 200,000 requests of each agreement trace, warm-up 10%, capacity 10% of the prefix's unique objects (object count), 16 shards, backend classes 5/20/100 ms with +-10% jitter, LRU/LFU/SIEVE/S3-FIFO, 5 repetitions (repetition loop outermost), one run at a time. Load generator, node and backend share the 16-thread laptop (blueprint pitfall; noted, not avoided). ENVIRONMENT.md refreshed at 00:47 and again at 01:12 after the run aborted once (port refusal, D-094; 14 finished rows kept, the rest resumed).

| File | Content |
|---|---|
| latency_raw.csv | 60 rows, Results schema (errors=0 in all) |
| latency_summary.csv | median / min / max over the 5 repetitions per workload x policy (protocol 10) |
| latency_simcheck.csv | simulator hit ratio on the same prefix and capacity, next to the server median |
| latency_run_progress.txt, latency_raw.csv.log | progress and process logs |

Results [RAN-CC] (medians over 5 repetitions; ms):

| Workload | Policy | Hit ratio | p50 | p95 | p99 |
|---|---|---|---|---|---|
| R1 | LRU | 0.342 | 1.75 | 104.7 | 109.6 |
| R1 | S3-FIFO | 0.337 | 2.73 | 104.7 | 109.5 |
| R1 | SIEVE | 0.318 | 5.04 | 104.9 | 109.6 |
| R1 | LFU | 0.241 | 5.67 | 105.6 | 109.7 |
| W1 | S3-FIFO | 0.595 | 0.64 | 103.4 | 109.4 |
| W1 | LFU | 0.594 | 0.65 | 103.5 | 109.4 |
| W1 | SIEVE | 0.594 | 0.65 | 103.4 | 109.4 |
| W1 | LRU | 0.550 | 0.70 | 104.1 | 109.5 |
| W4 | LFU | 0.234 | 18.90 | 106.9 | 110.1 |
| W4 | SIEVE | 0.234 | 18.90 | 106.9 | 110.1 |
| W4 | S3-FIFO | 0.233 | 18.91 | 106.9 | 110.1 |
| W4 | LRU | 0.227 | 18.99 | 106.9 | 110.1 |

Reading:
1. The target rate was held: median throughput 1,997.6-1,997.7 requests/s in every cell.
2. p95 and p99 are set by the slowest backend class (100 ms +-10%): whenever more than 5% of requests miss on 100 ms keys, p95 lands near 100-110 ms whatever the policy. Within a workload, policies differ by at most 0.9 ms in median p95 (R1 0.90, W1 0.77, W4 0.06). One W1 LFU repetition had p99 122.4 ms (others <= 109.6).
3. p50 follows the hit ratio. On R1 the share of fast responses (hits plus SETs) is close to 50%, so the median sits on the jump between fast and slow answers and moves between repetitions (LRU p50 0.98-3.67 ms).
4. Hit ratios agree with the simulator on W1 and W4 (within 0.05 pp, latency_simcheck.csv) but are 21-28 pp lower on R1. Cause shown (D-095): delayed hits. R1 repeats keys within milliseconds; while a miss waits 5-100 ms for the backend, further GETs of that key also miss (singleflight answers them MISS). An LRU simulation with fills delayed by each key's class delay gives 0.336 on R1 (server 0.342) and changes W1/W4 by <= 0.02 pp (docs/evidence/unit6/delayed_hits_lru.txt). The in-order agreement test (backend 0 ms) does not have this effect.
