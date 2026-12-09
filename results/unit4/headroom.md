# Unit 4 headroom (rule D-065)

Object-count capacity, six sizes, 10% warm-up. H = CLOCK, FIFO, LFU, LRU, S3-FIFO, SIEVE, W-TinyLFU. [RAN-CC]

**Gate verdict: PROCEED: learned eviction has room on W1_zipf_a0.6, W1_zipf_a0.8, W1_zipf_a1.0, W1_zipf_a1.2, W3_loop, W4_scan, W5_shift, W6_burst.**

ROOM = mean over sizes of (MR_best - MR_OPT) / MR_best, the largest per-trace gain any policy could reach (upper bound, not a forecast).

| Trace | In H1 pool | ROOM | Has room (>= 2%) |
|---|---|---|---|
| W1_zipf_a0.6 | yes | 22.8% | yes |
| W1_zipf_a0.8 | yes | 21.0% | yes |
| W1_zipf_a1.0 | yes | 18.7% | yes |
| W1_zipf_a1.2 | yes | 18.3% | yes |
| W2_uniform | no | 24.5% | not gated |
| W3_loop | yes | 2.8% | yes |
| W4_scan | yes | 8.1% | yes |
| W5_shift | yes | 18.2% | yes |
| W6_burst | yes | 21.2% | yes |
| W7_session | no | 26.4% | not gated |
| W8_sizecost | no | 21.0% | not gated |
| W9_session_sizecost | no | 26.4% | not gated |

| Trace | Size | Best heuristic | MR best | MR OPT | Gap (pp) | Gap / OPT |
|---|---|---|---|---|---|---|
| W1_zipf_a0.6 | 0.1% | S3-FIFO | 0.9546 | 0.9106 | 4.39 | 4.8% |
| W1_zipf_a0.6 | 1% | S3-FIFO | 0.8881 | 0.7821 | 10.60 | 13.5% |
| W1_zipf_a0.6 | 5% | W-TinyLFU | 0.7888 | 0.6093 | 17.95 | 29.5% |
| W1_zipf_a0.6 | 10% | W-TinyLFU | 0.7207 | 0.5123 | 20.85 | 40.7% |
| W1_zipf_a0.6 | 20% | W-TinyLFU | 0.6266 | 0.4127 | 21.39 | 51.8% |
| W1_zipf_a0.6 | 40% | W-TinyLFU | 0.4933 | 0.3229 | 17.04 | 52.8% |
| W1_zipf_a0.8 | 0.1% | S3-FIFO | 0.8302 | 0.7796 | 5.05 | 6.5% |
| W1_zipf_a0.8 | 1% | S3-FIFO | 0.7017 | 0.6166 | 8.51 | 13.8% |
| W1_zipf_a0.8 | 5% | S3-FIFO | 0.5787 | 0.4538 | 12.49 | 27.5% |
| W1_zipf_a0.8 | 10% | S3-FIFO | 0.5164 | 0.3754 | 14.10 | 37.6% |
| W1_zipf_a0.8 | 20% | W-TinyLFU | 0.4457 | 0.3033 | 14.24 | 47.0% |
| W1_zipf_a0.8 | 40% | LFU | 0.3537 | 0.2584 | 9.54 | 36.9% |
| W1_zipf_a1.0 | 0.1% | SIEVE | 0.5644 | 0.5162 | 4.82 | 9.3% |
| W1_zipf_a1.0 | 1% | S3-FIFO | 0.4103 | 0.3551 | 5.52 | 15.5% |
| W1_zipf_a1.0 | 5% | S3-FIFO | 0.3059 | 0.2436 | 6.22 | 25.5% |
| W1_zipf_a1.0 | 10% | S3-FIFO | 0.2658 | 0.2001 | 6.57 | 32.9% |
| W1_zipf_a1.0 | 20% | W-TinyLFU | 0.2280 | 0.1668 | 6.12 | 36.7% |
| W1_zipf_a1.0 | 40% | W-TinyLFU | 0.1882 | 0.1539 | 3.43 | 22.3% |
| W1_zipf_a1.2 | 0.1% | SIEVE | 0.3089 | 0.2711 | 3.78 | 14.0% |
| W1_zipf_a1.2 | 1% | SIEVE | 0.1762 | 0.1477 | 2.84 | 19.3% |
| W1_zipf_a1.2 | 5% | S3-FIFO | 0.1130 | 0.0904 | 2.26 | 25.0% |
| W1_zipf_a1.2 | 10% | S3-FIFO | 0.0942 | 0.0724 | 2.18 | 30.2% |
| W1_zipf_a1.2 | 20% | LFU | 0.0800 | 0.0605 | 1.95 | 32.2% |
| W1_zipf_a1.2 | 40% | LFU | 0.0671 | 0.0579 | 0.92 | 15.9% |
| W2_uniform | 0.1% | W-TinyLFU | 0.9991 | 0.9593 | 3.98 | 4.1% |
| W2_uniform | 1% | S3-FIFO | 0.9913 | 0.8722 | 11.91 | 13.7% |
| W2_uniform | 5% | W-TinyLFU | 0.9565 | 0.7243 | 23.22 | 32.1% |
| W2_uniform | 10% | LFU | 0.9133 | 0.6294 | 28.38 | 45.1% |
| W2_uniform | 20% | W-TinyLFU | 0.8270 | 0.5182 | 30.88 | 59.6% |
| W2_uniform | 40% | S3-FIFO | 0.6635 | 0.4096 | 25.39 | 62.0% |
| W3_loop | 0.1% | CLOCK | 1.0000 | 0.9919 | 0.81 | 0.8% |
| W3_loop | 1% | CLOCK | 1.0000 | 0.9189 | 8.11 | 8.8% |
| W3_loop | 5% | W-TinyLFU | 0.6118 | 0.5919 | 1.99 | 3.4% |
| W3_loop | 10% | W-TinyLFU | 0.1899 | 0.1812 | 0.86 | 4.8% |
| W3_loop | 20% | CLOCK | 0.1000 | 0.1000 | 0.00 | 0.0% |
| W3_loop | 40% | CLOCK | 0.1000 | 0.1000 | 0.00 | 0.0% |
| W4_scan | 0.1% | W-TinyLFU | 0.9831 | 0.8447 | 13.84 | 16.4% |
| W4_scan | 1% | LFU | 0.8320 | 0.5428 | 28.92 | 53.3% |
| W4_scan | 5% | LFU | 0.2001 | 0.2000 | 0.01 | 0.0% |
| W4_scan | 10% | LFU | 0.2000 | 0.2000 | 0.00 | 0.0% |
| W4_scan | 20% | CLOCK | 0.2000 | 0.2000 | 0.00 | 0.0% |
| W4_scan | 40% | CLOCK | 0.2000 | 0.2000 | 0.00 | 0.0% |
| W5_shift | 0.1% | S3-FIFO | 0.5504 | 0.4924 | 5.81 | 11.8% |
| W5_shift | 1% | S3-FIFO | 0.4388 | 0.3501 | 8.87 | 25.3% |
| W5_shift | 5% | CLOCK | 0.3561 | 0.2804 | 7.57 | 27.0% |
| W5_shift | 10% | LRU | 0.3245 | 0.2581 | 6.64 | 25.7% |
| W5_shift | 20% | LRU | 0.3051 | 0.2368 | 6.82 | 28.8% |
| W5_shift | 40% | LFU | 0.2770 | 0.2368 | 4.02 | 17.0% |
| W6_burst | 0.1% | S3-FIFO | 0.7851 | 0.7199 | 6.51 | 9.0% |
| W6_burst | 1% | S3-FIFO | 0.6554 | 0.5669 | 8.85 | 15.6% |
| W6_burst | 5% | S3-FIFO | 0.5396 | 0.4190 | 12.07 | 28.8% |
| W6_burst | 10% | S3-FIFO | 0.4805 | 0.3503 | 13.03 | 37.2% |
| W6_burst | 20% | S3-FIFO | 0.4165 | 0.2877 | 12.89 | 44.8% |
| W6_burst | 40% | LFU | 0.3352 | 0.2514 | 8.38 | 33.4% |
| W7_session | 0.1% | S3-FIFO | 0.8476 | 0.7941 | 5.35 | 6.7% |
| W7_session | 1% | S3-FIFO | 0.7103 | 0.6188 | 9.15 | 14.8% |
| W7_session | 5% | S3-FIFO | 0.5708 | 0.4387 | 13.21 | 30.1% |
| W7_session | 10% | S3-FIFO | 0.4942 | 0.3431 | 15.12 | 44.1% |
| W7_session | 20% | S3-FIFO | 0.4022 | 0.2410 | 16.12 | 66.9% |
| W7_session | 40% | LFU | 0.2743 | 0.1495 | 12.47 | 83.4% |
| W8_sizecost | 0.1% | S3-FIFO | 0.8308 | 0.7803 | 5.05 | 6.5% |
| W8_sizecost | 1% | S3-FIFO | 0.7022 | 0.6173 | 8.49 | 13.8% |
| W8_sizecost | 5% | S3-FIFO | 0.5792 | 0.4548 | 12.44 | 27.4% |
| W8_sizecost | 10% | S3-FIFO | 0.5171 | 0.3762 | 14.09 | 37.4% |
| W8_sizecost | 20% | S3-FIFO | 0.4464 | 0.3038 | 14.26 | 46.9% |
| W8_sizecost | 40% | LFU | 0.3543 | 0.2584 | 9.59 | 37.1% |
| W9_session_sizecost | 0.1% | S3-FIFO | 0.8476 | 0.7941 | 5.35 | 6.7% |
| W9_session_sizecost | 1% | S3-FIFO | 0.7103 | 0.6188 | 9.15 | 14.8% |
| W9_session_sizecost | 5% | S3-FIFO | 0.5708 | 0.4387 | 13.21 | 30.1% |
| W9_session_sizecost | 10% | S3-FIFO | 0.4942 | 0.3431 | 15.12 | 44.1% |
| W9_session_sizecost | 20% | S3-FIFO | 0.4022 | 0.2410 | 16.12 | 66.9% |
| W9_session_sizecost | 40% | LFU | 0.2743 | 0.1495 | 12.47 | 83.4% |
