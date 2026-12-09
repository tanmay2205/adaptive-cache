# PROJECT STATE (<=60 lines; replace, don't append)
Updated: 2026-12-09   Tags: phase-0, phase-1, protocol-v1, phase-2 (Unit 2 checkpoint commit)
Tier target: 2 (decide later; Tier 1 is the guaranteed minimum)
Last completed unit: 2 - Workloads and traces (docs/checkpoints/phase-2.md). Verdict: PASSED WITH OPEN ITEMS (real traces, D-053). Before it: Unit 1 (PASSED WITH ONE OWNER WAIVER), Unit 0
Current unit: 3 - Trace-driven simulator, classic policies and Belady OPT (blueprint Phase 3), autonomous mode (A9)
Next unit: 4 - Modern baselines and the headroom gate (blueprint Phase 4)   Status: not started; needs owner approval at Unit 3 end
In progress: Unit 3 started 2026-12-09 (D-053). Unit 2 open items: real traces not downloaded, R2 R3 formats UNVERIFIED, cluster/volume choice open
GitHub: remote origin https://github.com/tanmay2205/adaptive-cache (public), branch main. Rules (D-031): commit after every increment; push in batches when the assistant says a push is due; never force-push or rewrite history; if a push is rejected stop and paste the error; paper PDFs and long quotes are never committed; sign-in is done by the user in the browser
Frozen documents: docs/protocol.md at tag protocol-v1 (any change is a DEVIATION, protocol Section 17). Interfaces frozen: none yet (blueprint 3.3 and 3.4 are the plan)
Key decisions in force: Part 1D (D-001 to D-011) plus D-012 to D-053   Amendments in force: A1-A7, A9 autonomous mode (A8 PROPOSED, owner decides)
Confirmed results (pointers): Unit 2 workload properties, 63/63 checks [RAN-CC] (docs/evidence/unit2/inc8_checks.txt); no policy results yet
Protocol facts Unit 2 must follow: real traces R1 Twitter, R2 MSR Cambridge, R3 Tencent (reserve R4 to R6); subsampling = MurmurHash3 key hash, seed 0, power-of-two rate, cap 5,000,000 requests; floors 100,000 unique objects and 100-object cells; workloads W1 to W9 parameters fixed in Unit 2 before any policy runs; trace data never committed; licences re-read on download day
Open problems:
 - DEBT (D-043, D-044): criterion-7 retry; redone check questions Q1 to Q3; Unit 1 learning notes; Unit 1 exam (pass mark 18/24). None is done
 - supplied papers Catcher+, RoCoCache, EdgeFlow, CXL-KV, UMap, STCR2025 not cited in the related-work draft; distributed-caching theme thin
 - 38 ASSUMPTION lines in protocol.md; thresholds 5%, 5%, 2%, 1% have no source (D-042)
 - race detector works only in VS Code terminals (D-023, D-024); mechanism unproven
 - Docker's first command after idle failed twice, then worked (cause unconfirmed)
 - learning gap: slices, maps, structs not taught; goroutines only previewed (D-027); close it before Unit 5A (set a date)
 - CRLF warnings (core.autocrlf=true); revisit in Unit 5B
 - tools/make_context_packet.py picks the "last checkpoint" alphabetically (phase-9 sorts after phase-14); review before Unit 10
 - requirements.txt pins only pandas and matplotlib; cache/cmd/hello stays or goes in Unit 6
Assumptions: shell is PowerShell; dates from Get-Date; fallback heuristic S3-FIFO (D-041); data split 50/20/30 (D-040)
Environment: results/ENVIRONMENT.md (Date 2026-10-28), unchanged in Unit 1; Go 1.27.2, Python 3.13.7 (.venv), Docker 28.3.3
Machine-local setup (not in repo): VS Code user setting terminal.integrated.env.windows; go env CC=C:\msys64\ucrt64\bin\gcc.exe
Carry into Unit 2: docs/checkpoints/phase-1.md, this file, `git tag --list` output, protocol Sections 5 and 6, packet from `python tools/make_context_packet.py --unit 2`
NEXT ACTION (single, concrete): Unit 3 increment 1 - simulator runner (object-count capacity, warm-up) with FIFO and hand-checked tests