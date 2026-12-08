# Workload catalogue (Unit 2)

All synthetic workloads: seed 0, 2,000,000 requests, parameters frozen in
`sim/workloads/params.py` (D-048). Changing a parameter after any policy has run
on that workload is a DEVIATION (protocol 17). Statistics: `results/workloads/stats/*.json`
(definitions D-049). Checks: `docs/evidence/unit2/inc8_checks.txt`, 63 passed [RAN-CC].

Regenerate: `python -m sim.workloads.generate --out-dir data/workloads/run1`
then compare the SHA-256 values below (numpy 2.5.4, Python 3.13.7, Windows; another
numpy version may change the bytes).

| Workload | Designed to expose | Unique keys | One-hit fraction | Fitted alpha | SHA-256 (first 16) |
|---|---|---|---|---|---|
| W1 Zipf a=0.6 | skewed popularity, mild | 734,815 | 0.415 | 0.598 | b4e023f96e224e1b |
| W1 Zipf a=0.8 | skewed popularity | 584,010 | 0.511 | 0.801 | 4e3390a0fe3a5112 |
| W1 Zipf a=1.0 | skewed popularity | 342,403 | 0.621 | 1.000 | 91e1d663b4bc15f7 |
| W1 Zipf a=1.2 | skewed popularity, strong | 128,779 | 0.681 | 1.200 | 73896486b58f6e95 |
| W2 uniform | no pattern (control: learning must not win) | 864,607 | 0.313 | 0.061 | f4504f4932d56be3 |
| W3 loop | LRU's worst case: loop 1.10x the cache at the 10% size | 224,720 | 0.890 | 0.000 | 359a8eb8c925b305 |
| W4 hot set + scans | cache pollution by one-time scans | 420,000 | 0.952 | 0.035 | ec00034a6d995ff1 |
| W5 popularity shift | adaptation speed (hot set reshuffled every 200,000) | 491,695 | 0.572 | 0.930 | a9c2dacf194f31f6 |
| W6 viral bursts | sudden change (10 bursts of 1,000 new keys at 50%) | 562,760 | 0.525 | 0.801 | ff9b18764fb4b4a8 |
| W7 sessions | prefetchable "what comes next" chains | 276,543 | 0.170 | 0.781 | 022c63535f16679d |
| W8 size + cost | value-score terms (sizes median 4,079 B, p99 135,639 B; costs 1/10/100 ms) | 584,200 | 0.511 | 0.801 | 20c6b7cb96b6420c |
| W9 W7 + W8 | joint prefetch + value decision | 276,543 | 0.170 | 0.781 | e0e079f22b14dbd4 |

Notes
- Fitted alpha for W3-W9 is a description, not a target; only W1 has a target.
- W3 reuse distances: every repeat falls in 16,384-32,767, so LRU below about
  24,720 objects never hits (by construction, not a measured policy result).
- W7 has 190,148 sessions, 10.52 requests per session on average (model about 10.6).
- W9 has exactly the W7 key and session sequence; only sizes and costs differ.

Real traces R1-R3: loaders and download steps in `scripts/download/README.md`.
Defaults for missing fields: session "-" (R1 uses client id as an unvalidated proxy),
miss cost 1.000 ms, block traces 4,096-byte blocks (D-051). Not yet downloaded [NOT-RUN].
