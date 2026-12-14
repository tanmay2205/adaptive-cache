# Unit 8A cost table: simulator side [RAN-CC]

Python simulator on the owner's laptop (results/ENVIRONMENT.md, 2026-12-14 10:21). Requests [a, a + 100,000) after the model takes over at a (end of the training segment). Median over 5 repetitions (seeds 1-5), [min, max] over repetitions. Score = one model call on the K candidates' feature rows. Eviction = the whole decision (sample K keys, compute features, score, argmin). Throughput loss = 1 - (S3-FIFO time / learned time) on the same requests: the fallback with no model (13.6). These are not the Go system's numbers and are not judged against the H4 limits of 13.6 (system, E3, Unit 8B).

| Trace | Size | Policy | Model bytes | Score us (median) | Eviction us (median) [min, max] | Eviction us p99 | Sim req/s learned | Sim req/s S3-FIFO | Throughput loss [min, max] | Feature keys | Feature MB |
|---|---|---|---|---|---|---|---|---|---|---|---|
| R1_cluster45_sampled | 0.01 | Learned-g20-l3-K8 | 11340 | 24.2 | 53.8 [53.6, 54.2] | 152.0 | 31,070 | 718,929 | 95.7% [95.5, 95.8] | 608,656 | 188.0 |
| R1_cluster45_sampled | 0.01 | Learned-lr-l3-K16 | 168 | 10.8 | 66.1 [63.6, 66.7] | 185.3 | 25,635 | 730,988 | 96.5% [94.9, 96.6] | 608,656 | 188.0 |
| R1_cluster45_sampled | 0.1 | Learned-g20-l3-K8 | 11340 | 39.4 | 80.6 [79.2, 82.0] | 156.3 | 28,527 | 458,860 | 93.8% [93.7, 93.8] | 608,656 | 196.3 |
| R1_cluster45_sampled | 0.1 | Learned-lr-l3-K16 | 168 | 10.8 | 65.6 [64.7, 69.4] | 179.3 | 30,009 | 528,794 | 94.3% [93.6, 95.1] | 608,656 | 196.3 |
| R1_cluster45_sampled | 0.4 | Learned-g20-l3-K8 | 11340 | 39.4 | 77.1 [75.3, 78.3] | 155.9 | 33,457 | 507,232 | 93.4% [92.9, 93.8] | 608,656 | 196.3 |
| R1_cluster45_sampled | 0.4 | Learned-lr-l3-K16 | 168 | 16.0 | 82.8 [81.4, 85.0] | 166.6 | 30,886 | 498,042 | 93.7% [93.0, 93.8] | 608,656 | 196.3 |
| W1_zipf_a1.0 | 0.01 | Learned-g20-l3-K8 | 11340 | 24.7 | 52.7 [52.3, 53.2] | 165.5 | 33,444 | 864,676 | 96.1% [95.9, 96.3] | 231,929 | 73.6 |
| W1_zipf_a1.0 | 0.01 | Learned-lr-l3-K16 | 168 | 10.6 | 59.1 [58.8, 59.6] | 168.3 | 32,061 | 900,627 | 96.4% [96.2, 96.6] | 231,929 | 73.6 |
| W1_zipf_a1.0 | 0.1 | Learned-g20-l3-K8 | 11340 | 24.6 | 54.9 [54.5, 55.0] | 160.9 | 49,892 | 699,196 | 92.9% [92.2, 93.3] | 231,929 | 90.7 |
| W1_zipf_a1.0 | 0.1 | Learned-lr-l3-K16 | 168 | 10.9 | 65.5 [65.2, 72.5] | 182.5 | 43,475 | 701,036 | 93.9% [93.4, 94.7] | 231,929 | 90.7 |
| W1_zipf_a1.0 | 0.4 | Learned-g20-l3-K8 | 11340 | 24.6 | 52.4 [51.9, 53.3] | 153.7 | 68,094 | 725,913 | 90.7% [90.5, 91.3] | 231,929 | 90.7 |
| W1_zipf_a1.0 | 0.4 | Learned-lr-l3-K16 | 168 | 10.7 | 60.1 [59.8, 89.1] | 170.8 | 60,647 | 740,728 | 91.8% [91.7, 92.0] | 231,929 | 90.7 |

Feature MB = deep size (sys.getsizeof) of the Python feature state at a + 100,000; it holds every key seen so far (ml/features.FeatureState drops a key only on DELETE).

