# Unit 8A primary selection (validation window, D-111) [RAN-CC]

Pool (9 units): W1_zipf_a0.6, W1_zipf_a0.8, W1_zipf_a1.0, W1_zipf_a1.2, W3_loop, W4_scan, W5_shift, W6_burst, R1_cluster45_sampled. Seed 1. Value = mean over the pool of the per-trace value (13.3 formula, Form A against the best heuristic, validation window).

## LR: primary = Learned-lr-l2-K64

| Rank | Policy | Mean per-trace value |
|---|---|---|
| 1 | Learned-lr-l2-K64 | -2.37% |
| 2 | Learned-lr-l2-K32 | -2.60% |
| 3 | Learned-lr-l3-K16 | -2.86% |
| 4 | Learned-lr-l3-K32 | -3.18% |
| 5 | Learned-lr-l2-K16 | -3.19% |
| 6 | Learned-lr-l3-K8 | -3.33% |
| 7 | Learned-lr-l3-K64 | -3.62% |
| 8 | Learned-lr-l2-K8 | -4.44% |
| 9 | Learned-lr-l1-K8 | -7.04% |
| 10 | Learned-lr-l1-K16 | -7.82% |
| 11 | Learned-lr-l1-K32 | -8.73% |
| 12 | Learned-lr-l1-K64 | -9.29% |

Per trace for Learned-lr-l2-K64:

| Trace | Value | Sizes |
|---|---|---|
| W1_zipf_a0.6 | -0.92% | 6 |
| W1_zipf_a0.8 | -1.32% | 6 |
| W1_zipf_a1.0 | -1.14% | 6 |
| W1_zipf_a1.2 | -1.01% | 6 |
| W3_loop | -11.25% | 6 |
| W4_scan | -1.10% | 6 |
| W5_shift | -3.29% | 6 |
| W6_burst | -1.28% | 6 |
| R1_cluster45_sampled | +0.03% | 6 |

## GBDT: primary = Learned-g20-l2-K64

| Rank | Policy | Mean per-trace value |
|---|---|---|
| 1 | Learned-g20-l2-K64 | -3.04% |
| 2 | Learned-g20-l2-K32 | -3.22% |
| 3 | Learned-g20-l2-K16 | -3.63% |
| 4 | Learned-g20-l1-K16 | -3.82% |
| 5 | Learned-g20-l1-K32 | -4.20% |
| 6 | Learned-g20-l2-K8 | -4.45% |
| 7 | Learned-g20-l1-K8 | -4.49% |
| 8 | Learned-g20-l3-K8 | -4.51% |
| 9 | Learned-g20-l3-K16 | -4.67% |
| 10 | Learned-g50-l2-K64 | -4.74% |
| 11 | Learned-g50-l2-K32 | -5.03% |
| 12 | Learned-g20-l1-K64 | -5.03% |
| 13 | Learned-g50-l2-K16 | -5.41% |
| 14 | Learned-g20-l3-K32 | -6.05% |
| 15 | Learned-g50-l2-K8 | -6.07% |
| 16 | Learned-g50-l3-K16 | -6.67% |
| 17 | Learned-g50-l3-K8 | -6.80% |
| 18 | Learned-g50-l3-K32 | -7.03% |
| 19 | Learned-g20-l3-K64 | -7.54% |
| 20 | Learned-g50-l3-K64 | -7.57% |
| 21 | Learned-g50-l1-K8 | -9.55% |
| 22 | Learned-g50-l1-K16 | -10.75% |
| 23 | Learned-g50-l1-K32 | -11.79% |
| 24 | Learned-g50-l1-K64 | -12.04% |

Per trace for Learned-g20-l2-K64:

| Trace | Value | Sizes |
|---|---|---|
| W1_zipf_a0.6 | -1.15% | 6 |
| W1_zipf_a0.8 | -1.27% | 6 |
| W1_zipf_a1.0 | -1.62% | 6 |
| W1_zipf_a1.2 | -1.51% | 6 |
| W3_loop | -16.70% | 6 |
| W4_scan | -1.09% | 6 |
| W5_shift | -2.91% | 6 |
| W6_burst | -1.34% | 6 |
| R1_cluster45_sampled | +0.22% | 6 |

