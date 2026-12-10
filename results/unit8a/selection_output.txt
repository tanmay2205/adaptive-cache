# Unit 8A primary selection (validation window, D-111) [RAN-CC]

Pool (9 units): W1_zipf_a0.6, W1_zipf_a0.8, W1_zipf_a1.0, W1_zipf_a1.2, W3_loop, W4_scan, W5_shift, W6_burst, R1_cluster45_sampled. Seed 1. Value = mean over the pool of the per-trace value (13.3 formula, Form A against the best heuristic, validation window).

## LR: primary = Learned-lr-l3-K16

| Rank | Policy | Mean per-trace value |
|---|---|---|
| 1 | Learned-lr-l3-K16 | -2.86% |
| 2 | Learned-lr-l3-K32 | -3.18% |
| 3 | Learned-lr-l3-K8 | -3.33% |
| 4 | Learned-lr-l3-K64 | -3.62% |

Per trace for Learned-lr-l3-K16:

| Trace | Value | Sizes |
|---|---|---|
| W1_zipf_a0.6 | -1.87% | 6 |
| W1_zipf_a0.8 | -2.68% | 6 |
| W1_zipf_a1.0 | -1.65% | 6 |
| W1_zipf_a1.2 | -1.56% | 6 |
| W3_loop | -3.05% | 6 |
| W4_scan | -13.02% | 6 |
| W5_shift | -0.74% | 6 |
| W6_burst | -1.20% | 6 |
| R1_cluster45_sampled | +0.04% | 6 |

## GBDT: primary = Learned-g20-l3-K8

| Rank | Policy | Mean per-trace value |
|---|---|---|
| 1 | Learned-g20-l3-K8 | -4.51% |
| 2 | Learned-g20-l3-K16 | -4.67% |
| 3 | Learned-g20-l3-K32 | -6.05% |
| 4 | Learned-g50-l3-K16 | -6.67% |
| 5 | Learned-g50-l3-K8 | -6.80% |
| 6 | Learned-g50-l3-K32 | -7.03% |
| 7 | Learned-g20-l3-K64 | -7.54% |
| 8 | Learned-g50-l3-K64 | -7.57% |

Per trace for Learned-g20-l3-K8:

| Trace | Value | Sizes |
|---|---|---|
| W1_zipf_a0.6 | -2.03% | 6 |
| W1_zipf_a0.8 | -2.15% | 6 |
| W1_zipf_a1.0 | -2.67% | 6 |
| W1_zipf_a1.2 | -3.26% | 6 |
| W3_loop | -12.86% | 6 |
| W4_scan | -15.87% | 6 |
| W5_shift | -0.84% | 6 |
| W6_burst | -1.90% | 6 |
| R1_cluster45_sampled | +1.00% | 6 |

