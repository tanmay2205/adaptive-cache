# Unit 5B bottleneck analysis (blueprint Phase 5 exit)

All numbers [RAN-CC], run by Claude on the owner's machine (A9 c), results/ENVIRONMENT.md refreshed before each run, 5 repetitions, raw output in results/bench/ (see its README). Workload and harness: cache/internal/store/bench_test.go (Zipf 1.01 over 100,000 keys, 90% Get / 10% Set, a Set after every Get miss, capacity 10,000 items, goroutines 1/8/64). Machine: Ryzen 7 7840HS, 8 cores / 16 threads, Windows 11, Go 1.27.2.

## 1. Scaling before any change (results/bench/5b_before.txt)
| Config | 1 goroutine | 8 | 64 |
|---|---|---|---|
| LRU, 1 shard | 3.37 | 2.19 | 1.74 |
| LRU, 64 shards | 3.38 | 17.29 | 19.90 |
| SIEVE, 1 shard | 4.67 | 3.37 | 2.79 |
| SIEVE, 64 shards | 4.87 | 17.51 | 24.31 |

M ops/s, mean of 5. One shard gets slower as goroutines are added: every operation waits for one lock. With 64 shards, throughput grows about 5-6x from 1 to 64 goroutines, so it does not collapse (exit criterion).

## 2. Where the time goes
Mutex profile, LRU, 64 shards, 64 goroutines (results/bench/prof_before): 95% of lock waiting is on the shard locks, 60% of it from Get and 35% from Set. Get takes the write lock because an LRU hit moves the key in its list. Under Zipf traffic the hottest keys share a few shards, so those shards' locks are the hotspot.

## 3. Attempt 1: read-lock hit path (owner's choice; did not work, D-079)
Policies whose hit only sets a bit or counter (SIEVE, S3-FIFO, FIFO) did it atomically, so Get took only the read lock. Correct (golden test 60/60 exact), but slower: interleaved A/B, 5 rounds, LRU as unchanged control (results/bench/5b_ab_summary.csv):

| SIEVE | before | after |
|---|---|---|
| 1 shard, 8 goroutines | 2.35 | 1.41 (-40%) |
| 64 shards, 8 goroutines | 14.41 | 11.46 (-20%) |
| 64 shards, 64 goroutines | 21.50 | 17.45 (-19%) |

The profile after the change shows why: Get's lock wait fell to 2%, but Set's rose to 98%. A Go RWMutex writer waits for every active reader and blocks new readers while it waits. In this workload about a third of operations take the write lock (10% Sets plus a Set after every miss), so the hand-offs cost more than the parallel reads save. A read lock pays only when writes are rare. Reverted (commit c63c068).

Lesson on measuring: two separate runs 11 minutes apart differed by about 15% for unchanged LRU code. Only interleaved comparisons (variants run alternately) are quoted here.

## 4. Attempt 2: 256 shards (D-080)
Interleaved, 5 rounds, order alternated each round (results/bench/5b_shards_summary.csv):

| Config | 64 shards | 256 shards | change |
|---|---|---|---|
| LRU, 64 goroutines | 19.89 | 25.49 | +28% |
| SIEVE, 64 goroutines | 23.42 | 28.56 | +22% |
| LRU, 8 goroutines | 17.71 | 18.94 | +7% (ranges overlap) |
| SIEVE, 8 goroutines | 16.91 | 17.83 | +5% (ranges overlap) |
| 1 goroutine | | | no difference |

Lock wait per operation (LRU, 64 goroutines, mutex profile): 1.79 us at 64 shards, 1.28 us at 256 (-28%). Hit ratio cost of smaller shards (1 goroutine, same key stream): LRU 74.93% vs 74.91%, SIEVE 80.34% vs 80.25%.

## 5. Conclusions
1. The bottleneck is the shard lock, taken exclusively by both Get and Set.
2. Spreading load over more locks helps at high concurrency (+22-28% at 64 goroutines) at a hit-ratio cost of at most 0.1 points here. Store default stays 64 (a 256 default would reject caches under 256 items); 256 is the recommendation for the Phase 6 server setting, which the protocol fixes in Phase 6.
3. The remaining waiting is on the hottest keys' shards; more shards cannot split one key. Ideas not built (later, if needed): buffered hits (Caffeine-style), a lock-free hit path for read-mostly workloads only.

## 6. Limitations
- Get hit ratio is 90-96% at 8 goroutines but 75-81% at 1 or 64: the 8 goroutines start close together in the key stream and often read keys another goroutine just inserted. Comparisons between shard counts at the same goroutine count are fair; comparisons across goroutine counts include this effect. To fix in the Unit 6 load generator (spread start points).
- One machine, a laptop on Balanced power plan; micro-benchmark in one process, no network. Unit 6 measures through the server.
- One outlier: SIEVE, 64 shards, 1 goroutine, one repetition at 1.62 M ops/s (others 3.7-4.8); kept in the mean.
