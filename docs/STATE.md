# PROJECT STATE (<=60 lines; replace, don't append)
Updated: 2026-12-15   Tags: phase-0, phase-1, protocol-v1, phase-2, phase-3, phase-4, phase-5a, phase-5b, phase-6 (Unit 6 checkpoint commit), phase-6.1 (after review fixes, D-097 to D-100), phase-7 (Unit 7 checkpoint), phase-8a (Unit 8A checkpoint)
Tier target: 2 (decide later; Tier 1 is the guaranteed minimum)
Last completed unit: 8B - learned eviction, export and Go integration (docs/checkpoints/phase-8b.md; awaiting owner review, not tagged). Verdict: PASSED WITH NOTES; Go = Python, sim-vs-system 18/18 within 0.5 pp, preliminary H4 within limits. Before it: 8A (phase-8a), H1 negative
Current unit: none - Unit 8B checkpoint waiting for owner review (then push and tag phase-8b by the owner)
Next unit: 9 - safety guard and fallback (needs owner approval after Unit 8B review)
In progress: nothing. Unit 8B done [RAN-CC]: export (18 frozen model files), Go evaluator (no cgo), Go feature state, Go learned policy (Policy, Scorer, ByteObserver D-117), node -policy Learned -model, agreement 18/18, Go cost and node throughput (D-119). Commits b105347..(checkpoint), none pushed
GitHub: remote origin https://github.com/tanmay2205/adaptive-cache (public), branch main. Rules (D-031): commit after every increment; push in batches when the assistant says a push is due; never force-push or rewrite history; if a push is rejected stop and paste the error; paper PDFs and long quotes are never committed; sign-in is done by the user in the browser
Frozen documents: docs/protocol.md at tag protocol-v1 (any change is a DEVIATION, protocol Section 17). Interfaces frozen: none yet (blueprint 3.3 and 3.4 are the plan)
Key decisions in force: Part 1D (D-001 to D-011) plus D-012 to D-119   Amendments in force: A1-A7, A9 autonomous mode (A8 PROPOSED, owner decides)
Confirmed results (pointers): results/KEY_RESULTS.md R-601 to R-607, R-701 to R-704, R-801 to R-809 and R-810 to R-815 (Unit 8B: Go = Python 1.78e-15, feature parity exact, agreement 18/18, Go decision 1.8-11.2 us, request cost, node throughput -1.6/-2.2% preliminary; Unit 8A: H1 negative, cache-level arm, leakage repeat, test AUC, simulator cost, K sensitivity; Unit 7: overload drops, parity, L2 coverage, datasets; Unit 6: agreement 43/45, stability, stampede 50->1, latency baseline, delayed hits); Unit 5B golden 60/60 exact, docs/bottleneck-5b.md; Unit 2 workload properties 63/63; Unit 3 MRC + libCacheSim 180/180; Unit 4 SIEVE/S3-FIFO 36/36 exact, W-TinyLFU 29/36 (waived), headroom gate PROCEED with W2 caveat [RAN-CC]
Protocol facts Unit 2 must follow: real traces R1 Twitter, R2 MSR Cambridge, R3 Tencent (reserve R4 to R6); subsampling = MurmurHash3 key hash, seed 0, power-of-two rate, cap 5,000,000 requests; floors 100,000 unique objects and 100-object cells; workloads W1 to W9 parameters fixed in Unit 2 before any policy runs; trace data never committed; licences re-read on download day
Open problems:
 - DEBT (D-043, D-044, D-070): criterion-7 retry; redone check questions Q1 to Q3; Unit 1 learning notes; Unit 1 exam (pass mark 18/24); Unit 4 check questions. None is done
 - supplied papers Catcher+, RoCoCache, EdgeFlow, CXL-KV, UMap, STCR2025 not cited in the related-work draft; distributed-caching theme thin
 - 38 ASSUMPTION lines in protocol.md; thresholds 5%, 5%, 2%, 1% have no source (D-042)
 - race detector: on Windows -race fails (ThreadSanitizer error 87, since 2026-12-14, cause unknown); race tests run in Docker golang:1.27 (D-118)
 - Docker's first command after idle failed twice, then worked (cause unconfirmed)
 - learning gap (D-027): taught in docs/learning/unit-5a-concepts.md (2026-12-09); understanding not yet checked
 - CRLF warnings (core.autocrlf=true): harmless so far; git checkout restores CRLF, run gofmt -w after it
 - tools/make_context_packet.py picks the "last checkpoint" alphabetically (phase-9 sorts after phase-14); review before Unit 10
 - cache/cmd/hello still present (not removed in Unit 6)
 - Windows port refusals during long runs (D-092, D-094): retried; cause unconfirmed
 - delayed hits (D-095): literature search open; nothing cited
 - L2 boundary missing in 16 of 39 cells (D-107): owner kept the protocol rule (D-109); those cells have no L2 label
 - node CPU (OS count, D-099) varies up to 42 points between repetitions; cause unknown (D-100)
 - Unit 8A: R2/R3 not prepared (pool 9 of 11) and byte-capacity E2 measures not run (D-114); cause of the exit-4 run stop unknown (D-115)
 - feature state unbounded in simulator and Go (keys dropped only on DELETE); learned node 96-152 MB vs S3-FIFO 22-40 MB (R-815); bounding needs a change in both plus retraining
 - Unit 8B: Go learned policy DELETE/TTL behaviour not compared with the simulator (agreement traces have neither); H4 only preliminary (one cell, front end dominates, D-119)
Assumptions: shell is PowerShell; dates from Get-Date; fallback heuristic S3-FIFO (D-041); data split 50/20/30 (D-040)
Environment: results/ENVIRONMENT.md (Date 2026-12-15, refreshed 01:03 before the Unit 8B cost runs); Go 1.27.2 (Docker golang:1.27 = 1.27.5 for race tests), Python 3.13.7 (.venv), Docker 28.3.3
Machine-local setup (not in repo): VS Code user setting terminal.integrated.env.windows; go env CC=C:\msys64\ucrt64\bin\gcc.exe
Carry into Unit 2: docs/checkpoints/phase-1.md, this file, `git tag --list` output, protocol Sections 5 and 6, packet from `python tools/make_context_packet.py --unit 2`
NEXT ACTION (single, concrete): owner reviews docs/checkpoints/phase-8b.md; on approval the owner pushes and tags phase-8b, then approves Unit 9 (safety guard and fallback)