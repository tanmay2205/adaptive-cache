# EXPERIMENT LOG (chronological)
Format: date | question | command | result file | one-line conclusion


2026-10-11 | SMOKE TEST, NOT AN EXPERIMENT: can the Python toolchain read a CSV with pandas and write a PNG headless? | .venv\Scripts\python.exe sim/analysis/hello_plot.py | results/smoke/hello_plot.png | Wrote a 6-point plot (28536 bytes); the script's built-in checks passed and a screenshot shows the image matches the made-up CSV. No research conclusion.

2026-10-18 | CORRECTION to the 2026-10-11 smoke-test entry above: that date is wrong. The run happened after commit 73135ac (2026-10-12) and was committed in af7188d on 2026-10-18. See decision-log D-022. | n/a | results/smoke/hello_plot.png (unchanged) | Date correction only; the smoke-test result itself is unchanged.

2026-10-28 | Does the order of PATH entries decide whether Go's cgo race build works? (diagnostic experiment, not a research result) | PowerShell function that sets PATH from the saved Machine plus User PATH, then runs C:\Program Files\Go\bin\go.exe build -race -a runtime/cgo for four layouts (T1 to T4); verified in Increment 5e with a forced rebuild and three go test -race runs | none; terminal output pasted in chat only (RESULT V5, RESULT 5e) | MSYS2 first, or Git mingw64 removed: pass; MSYS2 last: fail; each layout run once; mechanism unproven; see decision-log D-023 and D-024