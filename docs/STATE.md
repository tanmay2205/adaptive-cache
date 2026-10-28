# PROJECT STATE (<=60 lines; replace, don't append)
Updated: 2026-10-28   Commit: see `git log -1` (checkpoint commit 0875cca)   Tag: phase-0 (on 0875cca, verified)
Tier target: 2 (decide later; Tier 1 is the guaranteed minimum)
Last PASSED unit: 0 - Environment and fundamentals (tag phase-0 verified on 0875cca; docs/checkpoints/phase-0.md)
Current unit: 0 close-out (learning notes + exam, protocol 11.1 steps 8 and 9)     Status: PASSED, LEARNING GATE PENDING
Next unit: 1 - Literature review and experiment protocol     Status: NOT STARTED
In progress: nothing in code; only the learning notes and exam remain for Unit 0
Interfaces frozen: none yet (blueprint 3.3 / 3.4 are the plan)
Key decisions in force: Part 1D of blueprint (D-001 to D-011), plus D-012 to D-027   Amendments in force: A1-A7
Confirmed results (pointers): none (Unit 0 produces no research numbers; results/smoke/hello_plot.png is made-up data)
Open problems:
 - race detector works only in VS Code terminals (D-023, D-024); mechanism unproven; why 5c and 5d passed is unexplained
 - Docker's first command after idle failed twice, then worked (cause unconfirmed)
 - learning gap: slices, maps, structs not taught (D-027); covered by the Unit 0 learning notes or the start of Unit 5A
 - CRLF warnings (core.autocrlf=true); revisit in Unit 5B
 - Unit 0 steps reported by the user without pasted output: Increment 6 steps a to e; optional pong-to-pang check
 - tools/make_context_packet.py picks the "last checkpoint" alphabetically (phase-9 sorts after phase-14); read from the script, not tested; review before Unit 10
Assumptions: shell is PowerShell; GitHub repo named adaptive-cache (D-012); dates from the machine clock
Environment: results/ENVIRONMENT.md (Date 2026-10-28); Go 1.27.2, Python 3.13.7 (.venv), Docker 28.3.3
Machine-local setup (not in repo): VS Code user setting terminal.integrated.env.windows; go env CC=C:\msys64\ucrt64\bin\gcc.exe
Layout notes: cache/cmd/hello/ is a throwaway smoke test (D-013); requirements.txt at root (D-016); results/smoke/ (D-014)
Packet note: the packet shows only the first 120 lines of the latest checkpoint; keep key facts near the top
NEXT ACTION (single, concrete): Run prompts/08_learning_notes.txt for Unit 0, then prompts/09_examine_me.txt (pass at 18/24 or more); then set "Current unit" to 1 and start Unit 1