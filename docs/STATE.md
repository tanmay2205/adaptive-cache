# PROJECT STATE (<=60 lines; replace, don't append)
Updated: 2026-10-28   Commit: baefd89 (last work commit; checkpoint commit pending)   Tag: (none yet; phase-0 pending)
Tier target: 2 (decide later; Tier 1 is the guaranteed minimum)
Last PASSED unit: none yet (Unit 0 awaits tag verification; see docs/checkpoints/phase-0.md)
Current unit: 0 - Environment and fundamentals     Status: COMPLETE EXCEPT TAG
In progress (this unit): nothing; remaining steps are saving the checkpoint files, committing and tagging phase-0
Interfaces frozen: none yet (blueprint 3.3 / 3.4 are the plan)
Key decisions in force: Part 1D of blueprint (D-001 to D-011), plus D-012 to D-027   Amendments in force: A1-A7
Confirmed results (pointers): none (Unit 0 produces no research numbers; results/smoke/hello_plot.png is made-up data)
Open problems:
 - phase-0 tag unverified until `git tag --list` shows it
 - race detector works only in VS Code terminals (D-023, D-024); mechanism unproven; why 5c and 5d passed is unexplained
 - Docker's first command after idle failed twice, then worked (cause unconfirmed)
 - learning gap: slices, maps, structs not taught (D-027)
 - ENVIRONMENT.md Date line must read 2026-10-28
 - CRLF warnings; revisit in Unit 5B
Assumptions: shell is PowerShell; GitHub repo named adaptive-cache (D-012); dates from the machine clock
Environment: results/ENVIRONMENT.md (filled 2026-10-18, updated 2026-10-28); Go 1.27.2, Python 3.13.7 (.venv), Docker 28.3.3
Machine-local setup (not in repo): VS Code user setting terminal.integrated.env.windows; go env CC=C:\msys64\ucrt64\bin\gcc.exe
Layout notes: cache/cmd/hello/ is a throwaway smoke test (D-013); requirements.txt at root (D-016); results/smoke/ (D-014)
NEXT ACTION (single, concrete): Save the checkpoint files, commit, tag phase-0, paste `git tag --list`; then run `python tools/make_context_packet.py --unit 1` and start Unit 1
