> POST-TAG UPDATE 2026-10-28 (supersedes the Tag line, criterion 9b and the Verdict below, which are the text as of the checkpoint commit): git tag --list shows phase-0; git rev-parse --short phase-0 = 0875cca; git log shows "(HEAD -> main, tag: phase-0)" on 0875cca [RAN-USER]. Criterion 9b: PASS. VERDICT: UNIT PASSED, 12 of 12 criteria PASS with evidence. Remaining non-blocking items are under Unresolved problems. The learning gate (protocol 11.1, steps 8 and 9) is still pending.

# CHECKPOINT: Unit 0 (Environment and fundamentals), blueprint Phase 0
Date: 2026-10-28
Last work commit: baefd89 (0 inc 5f). Checkpoint commit: the commit that adds this file; its hash is shown by `git rev-parse --short phase-0` once the tag exists.
Tag: phase-0 (to be created on the checkpoint commit; NOT yet proven)

## Implementation summary
1. Verified the toolchain: Go 1.27.2, Python 3.13.7, Git 2.45.2, Docker 28.3.3 (hello-world works).
2. Confirmed the 3.2 repo layout from the starter kit and added README stubs to 5 top-level folders.
3. Created the Go module github.com/tanmay2205/adaptive-cache/cache with a throwaway hello server (GET /ping returns pong) and 2 httptest tests.
4. Created the Python venv (.venv, ignored by Git), pinned pandas 3.0.6 and matplotlib 3.11.2 in requirements.txt, and wrote a headless hello plot script (made-up data).
5. Seeded docs/decision-log.md with blueprint Part 1D (D-001 to D-011) and started docs/experiment-log.md.
6. Filled results/ENVIRONMENT.md.
7. Found and fixed a Go race-detector failure on Windows: an old 32-bit MinGW gcc, then a PATH-order problem (Git's mingw64\bin ahead of MSYS2's ucrt64\bin). Fix is a VS Code user setting, outside the repo.
8. Verified the continuity files and tools/make_context_packet.py, including --run-tests.
No cache, simulator or ML code exists yet.

## Files created or modified (in the repo)
Created:
- cache/README.md, sim/README.md, ml/README.md, deploy/README.md, scripts/README.md: stubs saying what each folder is for
- cache/go.mod: Go module definition
- cache/cmd/hello/main.go: hello server (127.0.0.1:8080, -addr flag, header timeout)
- cache/cmd/hello/main_test.go: 2 httptest tests (/ping 200 pong; /nope 404)
- requirements.txt: pandas==3.0.6, matplotlib==3.11.2
- sim/analysis/hello_data.csv: 6 made-up rows
- sim/analysis/hello_plot.py: headless plot with built-in checks
- results/smoke/hello_plot.png: output of the script (28536 bytes)
- docs/checkpoints/phase-0.md: this file
Modified:
- docs/decision-log.md (appended only), docs/experiment-log.md (appended only)
- results/ENVIRONMENT.md (filled), prompts/00_UNIT0_start_message.txt (OS set to WINDOWS 11)
- docs/STATE.md (replaced at checkpoint)
Outside the repo (machine-local, not versioned):
- VS Code user settings.json, key terminal.integrated.env.windows at lines 27 to 30
- Go setting CC=C:\msys64\ucrt64\bin\gcc.exe in C:\Users\hp\AppData\Roaming\go\env
- MSYS2 in C:\msys64, with C:\msys64\ucrt64\bin added to the end of the Machine PATH
- .venv/ (ignored by Git)

## Architecture changes
None. No interfaces, schemas or data flow exist yet. The blueprint 3.3 interfaces (Policy, Scorer) are not created.

## Commands executed and actual results
Key lines, from pasted output:
- RESULT 1b: "go version go1.27.2 windows/amd64"; "Python 3.13.7"; "git version 2.45.2.windows.1"; "Docker version 28.3.3"; docker run hello-world printed "Hello from Docker!" on the 2nd attempt (the 1st failed: engine pipe not found).
- RESULT 2: 11 of 11 continuity paths True; "wrote .context\packet_0.md (26,166 chars, ~6,541 tokens...)".
- RESULT 4b: go.mod "module github.com/tanmay2205/adaptive-cache/cache / go 1.27.2"; both tests PASS; "ok ... cmd/hello 0.469s"; go vet silent. RESULT 4: curl.exe /ping 200 + "pong", /nope 404.
- RESULT 5: go test -race failed: "cc1.exe: sorry, unimplemented: 64-bit mode not compiled in" (C:\MinGW gcc 6.3.0, mingw32).
- RESULT 5b: MSYS2 gcc 16.2.0, "x86_64-w64-mingw32"; go env CC shows the MSYS2 path; go test -race then failed with "cgo.exe: exit status 2".
- RESULT 5d: go test -race -count=1 ./... ok twice, exit 0.
- RESULT 7: "wrote results\smoke\hello_plot.png (6 points, 28536 bytes)"; screenshot matches the CSV. RESULT 7b: pip install --dry-run -r requirements.txt: all requirements already satisfied.
- RESULT 8, 8c, 5f: decision log 24 rows, experiment log 3 entries, no deleted lines.
- RESULT 9b: no empty ENVIRONMENT.md fields; commit 5c1192f.
- RESULT V: git diff --name-status e66320f HEAD shows only A and M entries (no D); go test ./... -count=1 -v: 2 PASS, "ok ... 0.371s"; go vet silent; plot script rerun printed the same 28536 bytes with a clean tree; packet --run-tests worked. In the same run, go test -race failed with "cgo.exe: exit status 2" (exit 1).
- RESULT V3, V4, V5: PATH-order experiment. T1 saved PATH (MSYS2 last) FAIL; T2 MSYS2 first pass; T3 MinGW removed FAIL; T4 Git mingw64 removed pass.
- RESULT 5e: new VS Code terminal with the setting: go build -race -a runtime/cgo exit 0; go test -race -count=1 ./... ok x3, exit 0; control test in plain cmd FAILED as predicted; settings key appears once.
- RESULT 5f: commit baefd89 (3 files, +7 -1).
The test durations above are not performance figures and are not recorded as results (amendment A6).

## Benchmark / experiment results
n/a. Unit 0 ran no benchmarks. The only experiment-log entries are a smoke test with made-up data and the PATH-order diagnostic (no result file; terminal output only).

## EXIT CRITERIA TABLE
| # | Criterion | Status | Evidence |
|---|---|---|---|
| 1 | go, python, git, docker run hello-world work | PASS | RESULT 1b |
| 2 | 3.2 layout with README stubs | PASS | starter-kit tree in packet_0 (read-only), RESULT 3 (commit ac18fe4); data/ not seen locally, gitignored |
| 3 | Go hello server with /ping pong plus test | PASS | RESULT 4, 4b |
| 4 | Python script reads CSV with pandas and plots | PASS | RESULT 7, screenshot |
| 5 | experiment-log started | PASS | RESULT 8, 8c, 5f (3 entries) |
| 6 | decision-log seeded with Part 1D | PASS | RESULT 8 (D-001 to D-011); wording drafted from packet lines 147 to 159, not machine-compared |
| 7 | go test ./... passes | PASS | RESULT 4b, V (final state) |
| 8 | Python plot script runs | PASS | RESULT 7, V (final state) |
| 9a | Everything committed | PASS | RESULT V, 5f (baefd89, clean status) |
| 9b | Tagged phase-0 | UNVERIFIED | tag does not exist until the commands in the to-do list are run |
| 10 | Continuity files exist | PASS | RESULT 2 (11 of 11 True) |
| 11 | make_context_packet.py runs | PASS | RESULT 2, V2 (--list, --unit 0, --unit 0 --run-tests) |
| 12 | ENVIRONMENT.md filled | PASS with one pending edit | RESULT 9b, 5f; Date line still reads 2026-10-18 and is corrected in the to-do list |
Extra (not an exit criterion): race detector works in VS Code terminals: PASS (RESULT 5e); fails in plain cmd (RESULT 5e control).

## Verdict
UNIT NOT PASSED YET. 11 of 12 criteria are PASS with evidence. Criterion 9b (tag) is UNVERIFIED. The unit becomes PASSED when `git tag --list` shows phase-0 on the checkpoint commit. If it does not, Unit 0 is not passed.

## Unresolved problems
1. The phase-0 tag is not created yet.
2. Race-detector mechanism unproven: the PATH-order trigger is shown by single runs of each layout, and the DLL overlap is only consistent with a wrong-library explanation.
3. Not explained: why Increments 5c and 5d passed; why C:\msys64\ucrt64\bin was at the front of the PATH in RESULT V4.
4. Race tests work only from VS Code terminals; plain cmd and other tools still fail. The fix lives outside the repo.
5. Docker's first command after idle failed twice with the same pipe error, then worked (cause unconfirmed).
6. User-reported only, no output seen: Increment 6 steps a to e; the optional pong-to-pang failure check.
7. ENVIRONMENT.md Date line not yet updated.
8. Learning gap: slices, maps, structs not taught; goroutines only previewed (D-027).
9. Git warns "LF will be replaced by CRLF" (core.autocrlf=true); revisit if gofmt or golden-test files misbehave (Unit 5B).
10. pandas 3.0.6 and matplotlib 3.11.2 are newer than the assistant's working knowledge; only basic calls were exercised.
11. requirements.txt pins only 2 direct packages; helper versions are not pinned.
12. Whether cache/cmd/hello stays is decided when the real node server is built (Unit 6).

## Assumptions
- Shell is PowerShell; GitHub repo will be named adaptive-cache (D-012); dates come from the machine clock (D-022 explains an earlier mistake); the ENVIRONMENT.md Notes section is acceptable (D-025).

## Decisions made
D-001 to D-011 seeded from blueprint Part 1D; D-012 to D-024 made in Unit 0; D-025 to D-027 added at this checkpoint. Deviations from blueprint 3.2: D-013, D-014, D-016, D-025. No amendment IDs apply.

## Research implications
None for H1 to H5. No hypothesis was tested and no claim is newly supported. The plot data is made up and must never be cited. The only research-relevant output is infrastructure: a recorded environment (amendment A6) and a working race detector for Unit 5A.

## Interview questions this unit prepares you for
1. What is a data race, and how does Go's race detector find one?
2. Why test an HTTP handler with httptest instead of starting a server?
3. How do you make a Python experiment reproducible?
4. A build fails with only "exit status 2". How do you debug it?
5. Why keep an append-only decision log?

## Viva questions this unit prepares you for
1. Why a simulator plus a real system (D-001)?
2. Why Go for the cache and Python for ML (D-002, D-003)?
3. Why is the smoke-test data labelled "made-up" and kept out of results?
4. What does ENVIRONMENT.md say about when your benchmark numbers are valid?
5. You recorded a wrong date and a wrong diagnosis. How did you correct them, and why not edit the old rows?

## Concepts learned (explain these without Claude)
Go module and go test; HTTP handler, mux and httptest; pointers, interfaces and errors (basic); what a goroutine is (preview); data races and the race detector; cgo and why it needs a C compiler; Windows PATH search order and DLL loading; Python venv, pandas, headless matplotlib and pinned requirements; git commit vs tag; Docker image vs container; append-only logs and correcting by new rows.

## Next unit and what to carry
Unit 1: Literature review and experiment protocol (blueprint Phase 1). No implementation code. It must fix docs/protocol.md (amendment A5) at tag protocol-v1.
Carry into the next session: docs/checkpoints/phase-0.md, docs/STATE.md, `git tag --list` output, the packet from `python tools/make_context_packet.py --unit 1`, and these facts: race tests run only in VS Code terminals; the learning gap D-027; unproven race-detector mechanism.