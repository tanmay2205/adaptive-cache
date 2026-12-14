# Unit 8A: H1 on the test window [RAN-CC]

Simulator, object-count capacity, object miss ratio. Scored on the test segment (last 30%) for every policy (13.1). Value = per-trace value of 13.3: mean over sizes (capacity >= 100) of Form A against the best heuristic of the cell (13.2), learned miss ratio = mean of seeds 1-5. Positive = fewer misses than the best heuristic.

**Pool incomplete: 9 of 11 units** (W1_zipf_a0.6, W1_zipf_a0.8, W1_zipf_a1.0, W1_zipf_a1.2, W3_loop, W4_scan, W5_shift, W6_burst, R1_cluster45_sampled); R2 and R3 are not prepared (D-110).

Primaries (D-112): LR = Learned-lr-l3-K16, GBDT = Learned-g20-l3-K8. Comparison arm (not a subject of H1, protocol 3): CacheLevel-S3FIFO.

## Checks

- Cells with fewer than 5 seeds: 0 
- Cells excluded by the floor of 6.4 (capacity < 100): 0 
- Rows scored with no model (no_model=1): 0
- Rows labelled "model late" (model started after the test start, protocol 9): 0

## Per-trace values: Learned-lr-l3-K16

| Trace | Set | Value (Form A) | Form B | Seed min | Seed max | Worst size | vs FIFO | Sizes | Helps (13.5) |
|---|---|---|---|---|---|---|---|---|---|
| W1_zipf_a0.6 | pool | -3.19% | -2.95% | -3.21% | -3.18% | -11.77% | +7.80% | 6 | no |
| W1_zipf_a0.8 | pool | -5.48% | -4.65% | -5.49% | -5.47% | -24.28% | +12.85% | 6 | no |
| W1_zipf_a1.0 | pool | -1.93% | -1.87% | -1.94% | -1.92% | -4.92% | +22.58% | 6 | no |
| W1_zipf_a1.2 | pool | -2.13% | -2.04% | -2.18% | -2.10% | -5.59% | +28.98% | 6 | no |
| W3_loop | pool | -3.94% | -3.49% | -3.96% | -3.92% | -17.29% | +32.18% | 6 | no |
| W4_scan | pool | -21.73% | -11.20% | -21.79% | -21.69% | -114.60% | +0.96% | 6 | no |
| W5_shift | pool | -1.31% | -1.27% | -1.33% | -1.30% | -5.07% | +6.59% | 6 | no |
| W6_burst | pool | -1.63% | -1.58% | -1.65% | -1.61% | -3.52% | +14.63% | 6 | no |
| R1_cluster45_sampled | pool | -0.71% | -0.69% | -0.72% | -0.70% | -2.63% | +7.15% | 6 | no |
| W2_uniform | control | -0.07% | -0.07% | -0.08% | -0.06% | -0.18% | -0.01% | 6 | no |
| W7_session | reported | -0.87% | -0.86% | -0.88% | -0.85% | -2.33% | +17.33% | 6 | no |
| W8_sizecost | reported | -5.37% | -4.58% | -5.37% | -5.36% | -23.60% | +13.01% | 6 | no |
| W9_session_sizecost | reported | -0.86% | -0.84% | -0.87% | -0.85% | -2.32% | +17.34% | 6 | no |

## Per-trace values: Learned-g20-l3-K8

| Trace | Set | Value (Form A) | Form B | Seed min | Seed max | Worst size | vs FIFO | Sizes | Helps (13.5) |
|---|---|---|---|---|---|---|---|---|---|
| W1_zipf_a0.6 | pool | -2.58% | -2.50% | -2.59% | -2.57% | -4.53% | +8.30% | 6 | no |
| W1_zipf_a0.8 | pool | -2.55% | -2.46% | -2.57% | -2.54% | -5.43% | +15.18% | 6 | no |
| W1_zipf_a1.0 | pool | -3.03% | -2.92% | -3.05% | -3.01% | -5.14% | +21.79% | 6 | no |
| W1_zipf_a1.2 | pool | -3.50% | -3.34% | -3.57% | -3.44% | -6.22% | +28.12% | 6 | no |
| W3_loop | pool | -12.35% | -9.07% | -12.38% | -12.33% | -38.03% | +28.56% | 6 | no |
| W4_scan | pool | -24.40% | -17.28% | -24.45% | -24.36% | -63.61% | +0.19% | 6 | no |
| W5_shift | pool | -0.85% | -0.82% | -0.88% | -0.81% | -3.51% | +6.94% | 6 | no |
| W6_burst | pool | -2.19% | -2.09% | -2.20% | -2.17% | -6.63% | +14.23% | 6 | no |
| R1_cluster45_sampled | pool | +1.12% | +1.12% | +1.10% | +1.13% | +0.70% | +8.84% | 6 | no |
| W2_uniform | control | -0.07% | -0.07% | -0.09% | -0.05% | -0.12% | -0.01% | 6 | no |
| W7_session | reported | -4.39% | -4.11% | -4.42% | -4.36% | -10.87% | +14.51% | 6 | no |
| W8_sizecost | reported | -2.52% | -2.43% | -2.54% | -2.50% | -5.18% | +15.27% | 6 | no |
| W9_session_sizecost | reported | -4.39% | -4.11% | -4.42% | -4.36% | -10.87% | +14.51% | 6 | no |

## Per-trace values: CacheLevel-S3FIFO

| Trace | Set | Value (Form A) | Form B | Seed min | Seed max | Worst size | vs FIFO | Sizes | Helps (13.5) |
|---|---|---|---|---|---|---|---|---|---|
| W1_zipf_a0.6 | pool | -0.13% | -0.13% | -0.14% | -0.12% | -0.88% | +10.47% | 6 | no |
| W1_zipf_a0.8 | pool | +0.15% | +0.15% | +0.14% | +0.16% | -0.25% | +17.40% | 6 | no |
| W1_zipf_a1.0 | pool | -0.04% | -0.03% | -0.04% | -0.04% | -2.19% | +24.03% | 6 | no |
| W1_zipf_a1.2 | pool | -0.03% | -0.01% | -0.04% | -0.02% | -2.92% | +30.44% | 6 | no |
| W3_loop | pool | -19.46% | -12.23% | -19.46% | -19.46% | -66.58% | +25.11% | 6 | no |
| W4_scan | pool | -0.83% | -0.79% | -0.83% | -0.83% | -4.91% | +18.26% | 6 | no |
| W5_shift | pool | -4.19% | -3.81% | -4.23% | -4.18% | -10.66% | +3.64% | 6 | no |
| W6_burst | pool | -0.06% | -0.06% | -0.09% | -0.03% | -0.54% | +15.98% | 6 | no |
| R1_cluster45_sampled | pool | -0.18% | -0.18% | -0.19% | -0.18% | -0.68% | +7.64% | 6 | no |
| W2_uniform | control | -0.05% | -0.05% | -0.05% | -0.05% | -0.13% | +0.01% | 6 | no |
| W7_session | reported | +0.17% | +0.18% | +0.17% | +0.18% | -2.67% | +18.20% | 6 | no |
| W8_sizecost | reported | +0.21% | +0.21% | +0.21% | +0.21% | -0.10% | +17.52% | 6 | no |
| W9_session_sizecost | reported | +0.17% | +0.18% | +0.17% | +0.18% | -2.67% | +18.20% | 6 | no |

### Per size (seed-mean Form A against the best heuristic): Learned-lr-l3-K16

| Trace | 0.1% | 1% | 5% | 10% | 20% | 40% |
|---|---|---|---|---|---|---|
| W1_zipf_a0.6 | -0.66% | -0.83% | -0.59% | -1.47% | -11.77% | -3.80% |
| W1_zipf_a0.8 | -1.11% | -1.03% | -0.60% | -2.46% | -24.28% | -3.38% |
| W1_zipf_a1.0 | -2.35% | -1.11% | -0.62% | -2.98% | +0.40% | -4.92% |
| W1_zipf_a1.2 | -2.81% | -1.54% | -0.33% | -3.51% | +1.00% | -5.59% |
| W3_loop | +0.60% | +0.00% | -3.07% | -17.29% | -1.55% | -2.35% |
| W4_scan | +0.00% | -0.05% | -15.08% | -0.64% | -0.00% | -114.60% |
| W5_shift | -5.07% | -0.15% | -1.26% | -0.81% | -0.67% | +0.08% |
| W6_burst | -3.34% | -3.52% | -0.20% | -2.11% | +0.20% | -0.78% |
| R1_cluster45_sampled | +0.53% | +0.92% | +0.37% | -2.63% | -2.19% | -1.26% |
| W2_uniform | -0.00% | -0.01% | -0.05% | -0.11% | -0.09% | -0.18% |
| W7_session | -1.07% | -1.02% | -0.26% | +0.59% | -2.33% | -1.12% |
| W8_sizecost | -1.08% | -1.11% | -0.65% | -2.26% | -23.60% | -3.51% |
| W9_session_sizecost | -1.08% | -1.01% | -0.23% | +0.58% | -2.32% | -1.07% |

### Per size (seed-mean Form A against the best heuristic): Learned-g20-l3-K8

| Trace | 0.1% | 1% | 5% | 10% | 20% | 40% |
|---|---|---|---|---|---|---|
| W1_zipf_a0.6 | -0.89% | -2.09% | -1.89% | -4.48% | -4.53% | -1.59% |
| W1_zipf_a0.8 | -1.82% | -2.39% | -2.36% | -5.43% | -4.22% | +0.89% |
| W1_zipf_a1.0 | -4.04% | -3.35% | -2.90% | -5.14% | -2.95% | +0.18% |
| W1_zipf_a1.2 | -5.10% | -3.97% | -3.52% | -6.22% | -2.55% | +0.36% |
| W3_loop | +0.03% | +0.00% | -35.28% | -38.03% | -0.84% | -0.00% |
| W4_scan | -0.03% | -0.16% | -29.01% | -22.93% | -63.61% | -30.67% |
| W5_shift | -2.18% | +1.75% | -3.51% | -0.88% | -0.26% | -0.02% |
| W6_burst | -0.61% | -1.78% | -2.25% | -6.63% | -2.98% | +1.15% |
| R1_cluster45_sampled | +1.20% | +1.01% | +1.04% | +0.70% | +0.95% | +1.80% |
| W2_uniform | -0.00% | -0.02% | -0.07% | -0.08% | -0.12% | -0.12% |
| W7_session | -2.20% | -2.53% | -2.48% | -1.35% | -6.94% | -10.87% |
| W8_sizecost | -1.74% | -3.15% | -2.74% | -5.18% | -3.26% | +0.92% |
| W9_session_sizecost | -2.20% | -2.53% | -2.48% | -1.35% | -6.94% | -10.87% |

### Per size (seed-mean Form A against the best heuristic): CacheLevel-S3FIFO

| Trace | 0.1% | 1% | 5% | 10% | 20% | 40% |
|---|---|---|---|---|---|---|
| W1_zipf_a0.6 | +0.03% | +0.19% | -0.02% | -0.08% | -0.01% | -0.88% |
| W1_zipf_a0.8 | +0.48% | +0.64% | +0.03% | -0.00% | +0.00% | -0.25% |
| W1_zipf_a1.0 | -0.01% | +1.44% | +0.50% | +0.01% | -0.00% | -2.19% |
| W1_zipf_a1.2 | +0.21% | +1.04% | +1.46% | +0.04% | +0.00% | -2.92% |
| W3_loop | +0.00% | +0.00% | -66.58% | -50.16% | +0.00% | +0.00% |
| W4_scan | -0.02% | -0.03% | -4.91% | +0.00% | +0.00% | +0.00% |
| W5_shift | +0.61% | +0.53% | -5.14% | -10.66% | -10.32% | -0.13% |
| W6_burst | +0.29% | +0.33% | -0.54% | +0.01% | +0.00% | -0.49% |
| R1_cluster45_sampled | -0.04% | -0.20% | -0.68% | -0.14% | +0.00% | +0.00% |
| W2_uniform | +0.00% | -0.00% | -0.06% | -0.09% | -0.13% | +0.00% |
| W7_session | +0.49% | +0.77% | +0.86% | +1.30% | +0.29% | -2.67% |
| W8_sizecost | +0.51% | +0.80% | +0.05% | +0.01% | +0.00% | -0.10% |
| W9_session_sizecost | +0.49% | +0.77% | +0.86% | +1.30% | +0.29% | -2.67% |

## 13.4 "Learning helps overall" (pool of 9)

Holm family = the 2 primary tests run (object miss ratio, object-count capacity). Bootstrap: 10000 resamples of traces, seed 20261214. CacheLevel-S3FIFO is shown for comparison only (not in the Holm family).

| Policy | Mean | 95% CI | Median | 10th pct | Min | Non-zero | p (raw) | p (Holm) | Mean >= 2% | p < 0.05 | 10th pct >= -1% | Helps overall |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Learned-lr-l3-K16 | -4.67% | [-9.22%, -1.83%] | -2.13% | -8.73% | -21.73% | 9 | 1.0000 | 1.0000 | False | False | False | NO |
| Learned-g20-l3-K8 | -5.59% | [-10.94%, -1.58%] | -2.58% | -14.76% | -24.40% | 9 | 0.9961 | 1.0000 | False | False | False | NO |
| CacheLevel-S3FIFO | -2.75% | [-7.14%, -0.09%] | -0.13% | -7.24% | -19.46% | 9 | 0.9863 | n/a | False | False | False | n/a (arm) |

| Policy | Form B mean | W1 family mean (4) | Other pool mean (5) | vs FIFO: mean | median | 10th pct | worst-case degradation |
|---|---|---|---|---|---|---|---|
| Learned-lr-l3-K16 | -3.30% | -3.18% | -5.86% | +14.86% | +12.85% | +5.46% | -0.96% |
| Learned-g20-l3-K8 | -4.37% | -2.92% | -7.73% | +14.68% | +14.23% | +5.59% | -0.19% |
| CacheLevel-S3FIFO | -1.90% | -0.01% | -4.94% | +16.99% | +17.40% | +6.84% | -3.64% |

## 13.5 "Helps on a trace" and the W2 control

- Learned-lr-l3-K16: helps on no trace; helps on W2 (control): no.
- Learned-g20-l3-K8: helps on no trace; helps on W2 (control): no.

## Best single fixed heuristic over the pool (information, 13.2)

| Heuristic | Mean per-trace value against the per-cell best |
|---|---|
| W-TinyLFU (best) | -3.89% |
| S3-FIFO | -4.01% |
| SIEVE | -12.39% |
| CLOCK | -19.78% |
| LFU | -20.41% |
| LRU | -21.22% |
| FIFO | -31.56% |

Best heuristic per pool cell (count): CLOCK 8, FIFO 1, LFU 6, LRU 1, S3-FIFO 29, SIEVE 3, W-TinyLFU 6

## Post-model window (protocol 9)

Miss ratio from the request where the model started (end of the training segment, 50%) to the end of the trace, seed mean, mean over sizes. The baselines were not scored on this window, so it is shown as a miss ratio next to the test-window miss ratio, with no comparison.

| Trace | Learned-lr-l3-K16 post-model MR | Learned-lr-l3-K16 test MR | Learned-g20-l3-K8 post-model MR | Learned-g20-l3-K8 test MR |
|---|---|---|---|---|
| W1_zipf_a0.6 | 0.7506 | 0.7519 | 0.7505 | 0.7503 |
| W1_zipf_a0.8 | 0.5797 | 0.5831 | 0.5737 | 0.5733 |
| W1_zipf_a1.0 | 0.3261 | 0.3246 | 0.3309 | 0.3295 |
| W1_zipf_a1.2 | 0.1401 | 0.1396 | 0.1429 | 0.1423 |
| W3_loop | 0.5066 | 0.5062 | 0.5481 | 0.5453 |
| W4_scan | 0.4838 | 0.4792 | 0.4894 | 0.4847 |
| W5_shift | 0.3796 | 0.3812 | 0.3779 | 0.3784 |
| W6_burst | 0.5347 | 0.5350 | 0.5366 | 0.5360 |
| R1_cluster45_sampled | 0.3950 | 0.4013 | 0.3896 | 0.3946 |
| W2_uniform | 0.8904 | 0.8904 | 0.8903 | 0.8904 |
| W7_session | 0.5503 | 0.5497 | 0.5643 | 0.5640 |
| W8_sizecost | 0.5796 | 0.5832 | 0.5746 | 0.5741 |
| W9_session_sizecost | 0.5503 | 0.5496 | 0.5643 | 0.5640 |

## K sensitivity (sizes 1%, 10%, 40%; sensitivity runs, not tested, 13.4)

Mean over the pool of the per-trace value restricted to the three sizes. The primary K comes from the main runs.

| Config | K | Pool mean | W2 | W7 | W8 | W9 |
|---|---|---|---|---|---|---|
| lr | 8 | -5.54% | -0.07% | -1.56% | -2.79% | -1.56% |
| lr | 16 | -6.59% | -0.10% | -0.52% | -2.29% | -0.50% |
| lr | 32 | -8.59% | -0.06% | -0.05% | -2.23% | -0.05% |
| lr | 64 | -10.23% | -0.06% | +0.19% | -2.23% | +0.19% |
| g20 | 8 | -4.74% | -0.07% | -4.91% | -2.47% | -4.91% |
| g20 | 16 | -4.52% | -0.07% | -4.24% | -1.82% | -4.24% |
| g20 | 32 | -6.78% | -0.07% | -3.73% | -1.49% | -3.73% |
| g20 | 64 | -10.22% | -0.06% | -3.41% | -1.30% | -3.41% |

## Headroom closed (blueprint Phase 8: did learning close any of the gap to OPT?)

Room = mean over sizes of (MR_best - MR_OPT) / MR_best on the test window (Unit 4 definition). Closed = mean over sizes of (MR_best - MR_p) / (MR_best - MR_OPT), seed-mean MR_p; cells with MR_best = MR_OPT are left out. Negative = the policy moved away from OPT.

| Trace | Room | Closed: Learned-lr-l3-K16 | Closed: Learned-g20-l3-K8 | Closed: CacheLevel-S3FIFO |
|---|---|---|---|---|
| W1_zipf_a0.6 | +27.22% | -11.19% | -12.94% | +0.08% |
| W1_zipf_a0.8 | +24.47% | -19.38% | -15.47% | +2.16% |
| W1_zipf_a1.0 | +20.63% | -11.06% | -20.32% | +1.11% |
| W1_zipf_a1.2 | +19.91% | -11.64% | -20.58% | +0.76% |
| W3_loop | +2.57% | -118.79% | -650.15% | -1104.49% |
| W4_scan | +8.14% | -0.05% | -0.35% | -0.10% |
| W5_shift | +23.80% | -9.87% | -5.39% | -15.03% |
| W6_burst | +24.43% | -12.85% | -10.53% | +0.42% |
| R1_cluster45_sampled | +17.65% | -1.73% | +7.28% | -1.22% |
| W2_uniform | +29.12% | -0.19% | -0.19% | -0.14% |
| W7_session | +27.28% | -5.32% | -17.98% | +2.90% |
| W8_sizecost | +24.42% | -19.13% | -16.11% | +2.55% |
| W9_session_sizecost | +27.28% | -5.29% | -17.98% | +2.90% |

Figure: results/unit8a/h1_per_trace.png (per-trace values, all three policies).

## Rule outcome (mechanical, before interpretation)

H1 not supported: no trace outside W2 meets 13.5 for either primary (H1 part (a)), and neither primary meets 13.4 on the pool.
Pool incomplete (9 of 11 units). Object-count capacity only.

