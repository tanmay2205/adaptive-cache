# PROJECT STATE (<=60 lines; replace, don't append)
Updated: 2026-12-09   Tags: phase-0, phase-1, protocol-v1, phase-2, phase-3, phase-4, phase-5a, phase-5b (Unit 5B checkpoint commit)
Tier target: 2 (decide later; Tier 1 is the guaranteed minimum)
Last completed unit: 5B - Go engine part B (docs/checkpoints/phase-5b.md). Verdict: PASSED (note: first hotspot fix failed, reverted, D-079). Before it: 5A, Unit 4 (PASSED WITH ONE OWNER WAIVER), Unit 3, Unit 2 (open items), Unit 1, Unit 0
Current unit: none - STOPPED for owner review after Unit 5B (A9)
Next unit: 6 - server, fake backend, load generator   Status: not started; needs owner approval
In progress: nothing. Unit 2 open items: real traces not downloaded, R2 R3 formats UNVERIFIED, cluster/volume choice open. Byte capacity + Belady-size deferred to Phase 14 (D-069)
GitHub: remote origin https://github.com/tanmay2205/adaptive-cache (public), branch main. Rules (D-031): commit after every increment; push in batches when the assistant says a push is due; never force-push or rewrite history; if a push is rejected stop and paste the error; paper PDFs and long quotes are never committed; sign-in is done by the user in the browser
Frozen documents: docs/protocol.md at tag protocol-v1 (any change is a DEVIATION, protocol Section 17). Interfaces frozen: none yet (blueprint 3.3 and 3.4 are the plan)
Key decisions in force: Part 1D (D-001 to D-011) plus D-012 to D-081   Amendments in force: A1-A7, A9 autonomous mode (A8 PROPOSED, owner decides)
Confirmed results (pointers): Unit 5B golden test 60/60 exact, bottleneck analysis docs/bottleneck-5b.md; Unit 2 workload properties 63/63; Unit 3 MRC + libCacheSim 180/180 (docs/validation-unit3.md); Unit 4 SIEVE/S3-FIFO 36/36 exact, W-TinyLFU 29/36 (waived), headroom gate PROCEED with W2 caveat (results/unit4/headroom.md) [RAN-CC]; heuristics only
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
 - requirements.txt pins only pandas and matplotlib; cache/cmd/hello stays or goes in Unit 6
Assumptions: shell is PowerShell; dates from Get-Date; fallback heuristic S3-FIFO (D-041); data split 50/20/30 (D-040)
Environment: results/ENVIRONMENT.md (Date 2026-12-09, load refreshed before each Unit 5B benchmark run), unchanged in Unit 1; Go 1.27.2, Python 3.13.7 (.venv), Docker 28.3.3
Machine-local setup (not in repo): VS Code user setting terminal.integrated.env.windows; go env CC=C:\msys64\ucrt64\bin\gcc.exe
Carry into Unit 2: docs/checkpoints/phase-1.md, this file, `git tag --list` output, protocol Sections 5 and 6, packet from `python tools/make_context_packet.py --unit 2`
NEXT ACTION (single, concrete): owner reviews Unit 5B (docs/checkpoints/phase-5b.md, docs/bottleneck-5b.md), pushes main and tag phase-5b, then approves Unit 6 (decide server shard count there; 256 recommended, D-080)