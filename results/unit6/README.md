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
