# PROJECT STATE (<=60 lines; replace, don't append)
Updated: 2026-12-14   Tags: phase-0, phase-1, protocol-v1, phase-2, phase-3, phase-4, phase-5a, phase-5b, phase-6 (Unit 6 checkpoint commit), phase-6.1 (after review fixes, D-097 to D-100), phase-7 (Unit 7 checkpoint)
Tier target: 2 (decide later; Tier 1 is the guaranteed minimum)
Last completed unit: 7 - telemetry and dataset pipeline (docs/checkpoints/phase-7.md). Verdict: PASSED WITH NOTES (R1 parity: size follows the stored value, D-106; L2 boundary missing in 16 of 39 cells, D-107, rule kept by owner D-109). Before it: 6 (PASSED WITH NOTES), 5B, 5A, 4, 3, 2 (open items), 1, 0
Current unit: 8A - learned eviction, models and simulator (blueprint Phase 8 first half); started 2026-12-10, plan and owner choices D-110
Next unit: 8B - learned eviction, export and Go integration (needs owner approval after Unit 8A review)
In progress: Unit 8A COMPLETE, waiting for owner review (docs/checkpoints/phase-8a.md, verdict PASSED WITH NOTES). H1 answer NEGATIVE [RAN-CC]: on the test window neither primary (lr-l3-K16, g20-l3-K8, D-112) meets 13.4 (pool mean -4.67% / -5.59% against the best heuristic, Holm p 1.000) or 13.5 on any trace; W2 control not met; pool incomplete (9 of 11), object-count capacity only (D-114). Cache-level arm -2.75%. Leakage audit repeat 0 failures. Simulator cost: eviction decision median 52-83 us, p99 152-185 us, sim throughput 91-97% below S3-FIFO, feature state 74-196 MB (unbounded). Run incidents D-115. Datasets in data/datasets (not committed; manifests in results/unit8a/datasets).
GitHub: remote origin https://github.com/tanmay2205/adaptive-cache (public), branch main. Rules (D-031): commit after every increment; push in batches when the assistant says a push is due; never force-push or rewrite history; if a push is rejected stop and paste the error; paper PDFs and long quotes are never committed; sign-in is done by the user in the browser
Frozen documents: docs/protocol.md at tag protocol-v1 (any change is a DEVIATION, protocol Section 17). Interfaces frozen: none yet (blueprint 3.3 and 3.4 are the plan)
Key decisions in force: Part 1D (D-001 to D-011) plus D-012 to D-115   Amendments in force: A1-A7, A9 autonomous mode (A8 PROPOSED, owner decides)
Confirmed results (pointers): results/KEY_RESULTS.md R-601 to R-607, R-701 to R-704 and R-801 to R-809 (Unit 8A: H1 negative, cache-level arm, leakage repeat, test AUC, simulator cost, K sensitivity; Unit 7: overload drops, parity, L2 coverage, datasets; Unit 6: agreement 43/45, stability, stampede 50->1, latency baseline, delayed hits); Unit 5B golden 60/60 exact, docs/bottleneck-5b.md; Unit 2 workload properties 63/63; Unit 3 MRC + libCacheSim 180/180; Unit 4 SIEVE/S3-FIFO 36/36 exact, W-TinyLFU 29/36 (waived), headroom gate PROCEED with W2 caveat [RAN-CC]
Protocol facts Unit 2 must follow: real traces R1 Twitter, R2 MSR Cambridge, R3 Tencent (reserve R4 to R6); subsampling = MurmurHash3 key hash, seed 0, power-of-two rate, cap 5,000,000 requests; floors 100,000 unique objects and 100-object cells; workloads W1 to W9 parameters fixed in Unit 2 before any policy runs; trace data never committed; licences re-read on download day
Open problems:
 - DEBT (D-043, D-044, D-070): criterion-7 retry; redone check questions Q1 to Q3; Unit 1 learning notes; Unit 1 exam (pass mark 18/24); Unit 4 check questions. None is done
 - supplied papers Catcher+, RoCoCache, EdgeFlow, CXL-KV, UMap, STCR2025 not cited in the related-work draft; distributed-caching theme thin
 - 38 ASSUMPTION lines in protocol.md; thresholds 5%, 5%, 2%, 1% have no source (D-042)
 - race detector: works in any shell once C:\msys64\ucrt64\bin is on PATH (D-071)
 - Docker's first command after idle failed twice, then worked (cause unconfirmed)
 - learning gap (D-027): taught in docs/learning/unit-5a-concepts.md (2026-12-09); understanding not yet checked
 - CRLF warnings (core.autocrlf=true): harmless so far; git checkout restores CRLF, run gofmt -w after it
 - tools/make_context_packet.py picks the "last checkpoint" alphabetically (phase-9 sorts after phase-14); review before Unit 10
 - cache/cmd/hello still present (not removed in Unit 6)
 - Windows port refusals during long runs (D-092, D-094): retried; cause unconfirmed
 - delayed hits (D-095): literature search open; nothing cited
 - L2 boundary missing in 16 of 39 cells (D-107): owner kept the protocol rule (D-109); those cells have no L2 label
 - node CPU (OS count, D-099) varies up to 42 points between repetitions; cause unknown (D-100)
 - Unit 8A: R2/R3 not prepared (pool 9 of 11) and byte-capacity E2 measures not run (D-114); FeatureState unbounded (keys dropped only on DELETE); cause of the exit-4 run stop unknown (D-115)
Assumptions: shell is PowerShell; dates from Get-Date; fallback heuristic S3-FIFO (D-041); data split 50/20/30 (D-040)
Environment: results/ENVIRONMENT.md (Date 2026-12-14, refreshed before the Unit 8A cost table), unchanged in Unit 1; Go 1.27.2, Python 3.13.7 (.venv), Docker 28.3.3
Machine-local setup (not in repo): VS Code user setting terminal.integrated.env.windows; go env CC=C:\msys64\ucrt64\bin\gcc.exe
Carry into Unit 2: docs/checkpoints/phase-1.md, this file, `git tag --list` output, protocol Sections 5 and 6, packet from `python tools/make_context_packet.py --unit 2`
NEXT ACTION (single, concrete): owner reviews docs/checkpoints/phase-8a.md and results/unit8a/h1_report.md, pushes (commits + tag phase-8a), and approves or not the start of Unit 8B