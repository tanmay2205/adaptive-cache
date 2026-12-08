# PROJECT STATE (<=60 lines; replace, don't append)
Updated: 2026-12-08   Commit: see `git log -1` (Unit 1 checkpoint commit)   Tags: phase-0 (0875cca); phase-1 and protocol-v1 on the Unit 1 checkpoint commit (verified 2026-12-08: both on 758e7ad)
Tier target: 2 (decide later; Tier 1 is the guaranteed minimum)
Last completed unit: 1 - Literature review and experiment protocol (docs/checkpoints/phase-1.md). Verdict: PASSED WITH ONE OWNER WAIVER (criterion 7); tags verified 2026-12-08.. Before it: Unit 0 (tag phase-0 on 0875cca, exam 22/24)
Current unit: 2 - Workloads and traces (blueprint Phase 2), autonomous mode (A9)
Next unit: 2 - Workloads and traces (blueprint Phase 2)     Status: gate WAIVED by the owner 2026-12-08 (D-044); the waived items are DEBT, not a pass
In progress: Unit 2 inc 8 (paused 2026-12-08, usage limit). Done: inc 1-7 + 8a (pre-registered checks). Full-size W1-W9 generated twice into data/workloads/run1 and run2; all 9 hashes seen so far match (log docs/evidence/unit2/inc8_generate_and_stats.txt); stats run was still in progress
GitHub: remote origin https://github.com/tanmay2205/adaptive-cache (public), branch main. Rules (D-031): commit after every increment; push in batches when the assistant says a push is due; never force-push or rewrite history; if a push is rejected stop and paste the error; paper PDFs and long quotes are never committed; sign-in is done by the user in the browser
Frozen documents: docs/protocol.md at tag protocol-v1 (any change is a DEVIATION, protocol Section 17). Interfaces frozen: none yet (blueprint 3.3 and 3.4 are the plan)
Key decisions in force: Part 1D (D-001 to D-011) plus D-012 to D-052   Amendments in force: A1-A7, A9 autonomous mode (A8 PROPOSED, owner decides)
Confirmed results (pointers): none. Unit 1 ran no experiments; every number from papers is Author-reported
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
NEXT ACTION (single, concrete): confirm the inc 8 log finished, then run `python -m sim.workloads.check_unit2 docs/evidence/unit2/inc8_generate_and_stats.txt results/workloads/stats data/workloads/run1`, save its output to docs/evidence/unit2/, commit, write docs/workloads.md and docs/learning/unit-2-study-bank.md, then VERIFY and stop for the owner. Open: choose R1 cluster / R2 volume / R3 file; R2 R3 formats UNVERIFIED (D-051); downloads NOT-RUN