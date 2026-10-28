# Learning notes: Unit 0 (Environment and fundamentals), blueprint Phase 0

Sources used: only the checkpoint (`docs/checkpoints/phase-0.md`) and these three code files:

- `cache/cmd/hello/main.go`
- `cache/cmd/hello/main_test.go`
- `sim/analysis/hello_plot.py`

Gaps found:

- **No `REFERENCES.md` or `KEY_RESULTS`** was attached. Section 4 therefore cannot cite prior work, and the cheat sheet uses the checkpoint's own recorded results.
- **The decision-log text was not attached**, only the IDs. A decision is described only where the checkpoint says what it was.

The checkpoint's post-tag update supersedes its own Verdict: the tag `phase-0` exists on `0875cca`, and the unit passed 12 of 12 criteria.

---

## 1. Beginner explanation

Imagine you are about to open a shop. Before you stock any goods, you check that the lights work, the till opens and the door unlocks. Unit 0 was that check for a project that will later become a "cache" (a fast store that keeps popular items close by). No real shop exists yet.

- **Tools:** I checked four tools on my Windows laptop: Go, Python, Git and Docker.
- **Test counter:** I built a tiny one in Go. If you say "/ping", it answers "pong". If you ask for something it doesn't sell, it answers "404" (not found).
- **Test printer:** A Python script reads six made-up numbers and draws a chart. The numbers are fake, so they are never used as results.
- **Notebooks:** I started two, one for decisions and one for experiments. We only add lines and never erase, so mistakes are fixed by writing a correction.

One tool, the "race detector", failed at first. It catches two workers touching the same thing at the same moment. The cause was the order in which Windows searches its folders. A VS Code setting fixed it. At the end all 12 checks passed and the work was saved under the tag `phase-0`. We learned nothing about caching yet.

---

## 2. Technical explanation

### What was built

- **Go module:** `github.com/tanmay2205/adaptive-cache/cache`.
- **Hello server:** `cmd/hello/main.go`.
  - It listens on `127.0.0.1:8080`, which is this machine only. The address can be changed with the `-addr` flag.
  - It sets a 5-second `ReadHeaderTimeout`. This is a limit on how long a client may take to send its request headers.
  - `pingHandler` writes the text `pong`.
  - `newMux()` builds an `http.ServeMux`, a router that maps URL paths to handler functions. Splitting `newMux()` out of `main()` lets tests call the router directly without opening a network port.
- **Go tests:** `main_test.go` has two tests that use `httptest`, Go's tool for faking requests and recording replies. One checks that `/ping` returns 200 and `pong`. The other checks that `/nope` returns 404.
- **Python script:** `hello_plot.py` reads `hello_data.csv` into a pandas DataFrame (a table) and draws a line chart with matplotlib.
  - It uses the `Agg` backend, so it draws to a file with no window.
  - It asserts that the columns are `["x","y"]` and that the output starts with the PNG signature bytes.
  - It produced `results/smoke/hello_plot.png`: 6 points, 28536 bytes.
- **Reproducibility:**
  - A virtual environment (`.venv`, ignored by Git).
  - `requirements.txt` pins pandas 3.0.6 and matplotlib 3.11.2.
  - `results/ENVIRONMENT.md` is filled in.
- **Logs:**
  - `docs/decision-log.md` was seeded with D-001 to D-011 from blueprint Part 1D.
  - D-012 to D-024 were made in Unit 0, and D-025 to D-027 were added at the checkpoint.
  - `docs/experiment-log.md` has 3 entries.
  - Both logs are append-only.

### Data structures, algorithms, complexity

The only structures are the router's path-to-handler mapping and the pandas table of 6 rows. There is no algorithm of our own. The handler does the same fixed work for each request, and the checkpoint records no timing or complexity measurements. The test durations (for example 0.371s) are explicitly not performance figures (amendment A6).

### Concurrency model

We wrote none. The code has no goroutines (Go's lightweight threads) and no shared state. Goroutines were only previewed (D-027). My inference, not a recorded fact, is that our own code therefore cannot contain a data race. The race-detector failure was a toolchain problem, not a code bug.

### Interfaces

The blueprint 3.3 interfaces (`Policy`, `Scorer`) are not created. No schemas or data flow exist.

### Design decisions (only those the checkpoint describes)

| ID | What the checkpoint says |
|---|---|
| D-001 | Build a simulator plus a real system |
| D-002 / D-003 | Go for the cache, Python for ML |
| D-012 | GitHub repo named `adaptive-cache` |
| D-013, D-014, D-016, D-025 | Deviations from blueprint 3.2 layout; the contents are not in the checkpoint. D-025 also accepts the Notes section in ENVIRONMENT.md. |
| D-022 | Explains an earlier date mistake; dates now come from the machine clock |
| D-027 | Learning gap: slices, maps and structs not taught; goroutines only previewed |

### Rejected alternatives

The checkpoint records no formally rejected design alternatives. It records only rejected diagnoses and tools. The old 32-bit MinGW compiler was replaced by MSYS2, and the first PATH-order explanation was tested and corrected.

---

## 3. Interview explanation

### 90-second spoken answer

"My project is an adaptive cache with a simulator and a real Go system. The first unit was a foundation, not a feature. I verified Go, Python, Git and Docker on Windows. I built a throwaway Go server where `/ping` returns `pong`, with two `httptest` tests, and a headless Python plot script that reads a CSV with pandas. I pinned dependency versions and recorded the environment so later benchmark numbers are interpretable.

The interesting part was a bug. `go test -race` failed. First, an old 32-bit MinGW gcc couldn't compile in 64-bit mode. After installing a 64-bit MSYS2 gcc, it still failed with a bare `cgo.exe: exit status 2`. I ran a controlled PATH experiment: it failed when MSYS2 was last on the PATH and passed when it was first. It also failed with the old MinGW removed, and passed with Git's `mingw64\bin` removed. So I fixed it with a VS Code terminal setting and re-ran the race tests three times in a new terminal. They passed. I also ran a control in plain cmd, which failed as predicted. I'm honest that the exact mechanism is unproven. The unit ended 12 of 12 criteria, tagged `phase-0`."

### 5-minute version with whiteboard sketch

**Sketch (draw this as you talk):**

```text
+-------------+    +---------------+    +------------------+
|  Go server  |    | Python plot   |    | Docs and logs    |
|             |    |               |    |                  |
|  client --> |    | CSV           |    | decision-log     |
|  ServeMux   |    |  |            |    | experiment-log   |
|    |        |    |  v            |    | (append-only)    |
|    v        |    | DataFrame     |    |                  |
| pingHandler |    |  |            |    |                  |
|  (/ping)    |    |  v            |    |                  |
|             |    | PNG (Agg)     |    |                  |
| test ..> mux|    |               |    |                  |
| (httptest,  |    | data = made-up|    |                  |
|  no network)|    |               |    |                  |
+-------------+    +---------------+    +------------------+
           Unit 0 scope: NO cache code yet

PATH (search order, first to last):
  [Git mingw64\bin] ... [other entries] ... [MSYS2 ucrt64\bin]
  T1 MSYS2 last ............ FAIL
  T2 MSYS2 first ........... pass
  T3 MinGW removed ......... FAIL
  T4 Git mingw64\bin removed pass

Fix (outside repo):
  [VS Code user setting: terminal.integrated.env.windows]
  works in VS Code terminals only; plain cmd still fails
```

**Step-by-step narration:**

1. **Draw three boxes in a row:** "Go server", "Python plot", "Docs and logs". Say this is the Unit 0 scope, and write "no cache code yet" underneath.
2. **Under the Go box,** draw a client arrow into a router box (`ServeMux`) that points at `pingHandler`. Say `/ping` goes to the handler and `/nope` gets 404 from the router. Draw a dotted arrow from the test to the router, bypassing the network, and say that is what `httptest` does.
3. **Under the Python box,** draw CSV → DataFrame → PNG. Say `Agg` means no window, the script checks the PNG header, and the data is made up and never cited.
4. **Under the docs box,** write "append-only". Say corrections are new rows, with the example that a wrong date and a wrong diagnosis were both corrected that way.
5. **Draw a horizontal PATH list** with Git `mingw64\bin` first and MSYS2 `ucrt64\bin` last. Say the race detector needs cgo, which needs a working C compiler. The experiment table was T1 MSYS2 last: fail. T2 MSYS2 first: pass. T3 MinGW removed: fail. T4 Git `mingw64\bin` removed: pass.
6. **Draw the fix** as a box outside the repo labelled "VS Code user setting `terminal.integrated.env.windows`". Say the limitation is that it works only in VS Code terminals, and plain cmd still fails.
7. **Close with the trade-off:** the fix lives outside the repo, so it is machine-local and not versioned. I recorded that as an unresolved problem rather than hiding it.

---

## 4. Research explanation

- **Hypotheses:** This unit relates to none of H1 to H5. No hypothesis was tested and no claim is newly supported. The only research-relevant outputs are infrastructure: a recorded environment (amendment A6) and a working race detector for Unit 5A.
- **What the evidence shows:** The toolchain works, with the versions recorded in ENVIRONMENT.md. Under the VS Code terminal setting, the race tests passed three times.
- **What it does NOT show:**
  - Nothing about cache behaviour, hit rates, speed or ML.
  - The plot data is made up and must never be cited.
  - The test durations are not performance results.
- **Limitations and threats to validity:**
  - The race-detector mechanism is unproven. The PATH-order trigger rests on single runs of each layout. Why Increments 5c and 5d passed, and why `ucrt64\bin` was at the front of the PATH in RESULT V4, are unexplained.
  - The fix works only in VS Code terminals. It lives outside the repo.
  - Docker's first command after idle failed twice with the same pipe error before working, and the cause is unconfirmed.
  - pandas 3.0.6 and matplotlib 3.11.2 are newer than the assistant's working knowledge. Only basic calls were exercised.
  - `requirements.txt` pins only the 2 direct packages.
  - Increment 6 steps a to e, and the optional pong-to-pang failure check, are user-reported only. No output was seen.
  - `core.autocrlf=true` makes Git warn about line endings, which could matter for gofmt or golden-test files (Unit 5B).
- **Prior work (`REFERENCES.md`):** I can't relate this to prior work because that file was not provided and the checkpoint cites none. Unit 1 is the literature review.

---

## 5. Likely viva questions

1. **Why a simulator plus a real system (D-001)?**
   The checkpoint gives the decision but not its full rationale, and your decision-log row has the wording. In short, the two systems serve different purposes, and you should cite the D-001 row rather than invent a reason.
   *Follow-up:* What can the real system show that the simulator cannot?

2. **Why Go for the cache and Python for ML (D-002, D-003)?**
   They are recorded as decisions, and the code reflects the split. The cache is Go (`cache/`) and the analysis is Python (`sim/analysis`, `ml/`). Quote the log rows for the reasons.
   *Follow-up:* What would change if the ML had to run inside the cache node?

3. **Why is the smoke-test data labelled "made-up" and kept out of results?**
   The data is invented to test the pipeline, so it carries no evidence. Axis labels and the title say "made-up", and the output lives in `results/smoke/`. Citing it would be fabricating results.
   *Follow-up:* How would you stop it being cited by accident?

4. **How does the Go test avoid starting a real server?**
   `newMux()` returns the router, and the test sends a fake request through `ServeHTTP` into a recorder. This tests routing and handler logic without a port or network.
   *Follow-up:* What does this approach not test? (For example, `ReadHeaderTimeout` and real network behaviour.)

5. **How do you make the Python experiment reproducible?**
   Use a virtual environment ignored by Git, pinned versions in `requirements.txt`, and a headless script that resolves paths from its own location. ENVIRONMENT.md records the setup.
   *Follow-up:* What is still not reproducible? (Helper package versions are not pinned.)

6. **What does ENVIRONMENT.md say about when your benchmark numbers are valid?**
   I can't quote it, because its content was not attached. The checkpoint says only that it records the environment (amendment A6) and that test durations are not recorded as results. Answer from the file itself.
   *Follow-up:* Which fields would invalidate a comparison if they changed?

7. **The race test failed with only "exit status 2". How did you debug it?**
   I recorded each failure and changed one variable at a time. The first error named the old 32-bit gcc 6.3.0. After installing gcc 16.2.0 the error became opaque, so I ran four PATH layouts (T1 to T4) and compared results.
   *Follow-up:* Why are single runs of each layout weak evidence?

8. **What is the data race detector, and why does it need a C compiler here?**
   It finds unsynchronised concurrent access to the same memory. The checkpoint states that on this setup it needs cgo, and cgo needs a C compiler, which is why a gcc problem broke it. The deeper mechanism I did not study.
   *Follow-up:* Does your own code contain any concurrency to race on? (No, by inference.)

9. **You recorded a wrong date and a wrong diagnosis. How did you correct them, and why not edit the old rows?**
   I appended new rows that supersede the old ones. D-022 explains the date mistake. Append-only logs keep the history of what was believed and when, so the correction is auditable.
   *Follow-up:* What is the cost of this approach?

10. **Your fix is outside the repository. Why does that matter for the research?**
    Anyone cloning the repo cannot reproduce the working race detector without repeating the machine setup. It is recorded in the checkpoint but not versioned, and it works only in VS Code terminals. For Unit 5A this is a known risk.
    *Follow-up:* How would you make it reproducible?

---

## 6. Likely placement questions

Answers marked **(general)** use standard knowledge, not facts from this unit.

| # | Type | Question | Model answer | Based on this unit? |
|---|---|---|---|---|
| 1 | Coding | Implement an LRU cache | A hash map plus a doubly linked list gives O(1) get and put. **(general)** | No, the cache is not built yet |
| 2 | Coding | Write an HTTP handler and test it | Write `pingHandler`, build a mux, and test with `httptest.NewRequest` and `NewRecorder`, as in `main_test.go`. | **Directly** |
| 3 | DSA | How would you route URL paths to handlers? | A map from path to function. `ServeMux` does this, matching `/ping` to `pingHandler`. | **Directly** (basic) |
| 4 | System design | Design a distributed cache | Nodes, a hashing scheme, eviction, and failure handling. **(general)** The project's real node server is Unit 6. | No |
| 5 | System design | How would you make your results reproducible? | Pin versions, record the environment, keep append-only logs, and tag checkpoints. | **Directly** |
| 6 | Concurrency | What is a data race, and how do you find one? | Two goroutines access the same memory with no synchronisation and at least one writes. Go's `-race` flag detects this. | **Directly** (preview only, D-027) |
| 7 | Concurrency | How do you protect a shared map in Go? | A mutex or channels. **(general)** I have not learned maps or goroutines in depth (D-027). | No, flag it as a gap |
| 8 | ML | Why separate the ML code from the serving code? | Different languages and lifecycles. The project uses Go for the cache and Python for ML (D-002, D-003). | Partly |
| 9 | Behavioural | Tell me about debugging a hard problem | Use the race-detector story: two failures, a controlled experiment, a fix, and honesty about the unproven mechanism. | **Directly** |
| 10 | Behavioural | Tell me about a mistake you made | A wrong date and a wrong diagnosis were recorded, then corrected by new rows rather than edits (D-022). | **Directly** |

---

## 7. Questions I must be able to answer without assistance

1. What does `/ping` return, and what does an unknown path return?
2. Why is `newMux()` separate from `main()`?
3. What does `httptest` let you do?
4. What is the `Agg` backend and why use it?
5. What does `hello_plot.py` assert before it finishes?
6. Why is the plot data labelled "made-up"?
7. What were the two race-detector errors, in order?
8. What were the four PATH experiments (T1 to T4) and their results?
9. Where does the race-detector fix live, and where does it not work?
10. What does "append-only" mean for the logs, and why use it?
11. What is the difference between a Git commit and a tag, and what is `phase-0` pointing to?
12. Name three unresolved problems from the checkpoint.

### ANSWER KEY

1. `/ping` returns 200 with body `pong`. An unknown path such as `/nope` returns 404.
2. It lets tests call the router directly, with no network port.
3. It fakes a request and records the reply, so handlers can be tested without a server.
4. It draws to files only, with no window, so the script runs headless.
5. The columns are exactly `["x","y"]`, and the output file starts with the PNG signature bytes.
6. It is invented to test the pipeline. It carries no evidence and must never be cited.
7. First, `cc1.exe: sorry, unimplemented: 64-bit mode not compiled in` (old 32-bit MinGW gcc 6.3.0). Second, `cgo.exe: exit status 2` after MSYS2 gcc 16.2.0 was installed.
8. T1, saved PATH with MSYS2 last: FAIL. T2, MSYS2 first: pass. T3, MinGW removed: FAIL. T4, Git `mingw64\bin` removed: pass.
9. It is a VS Code user setting (`terminal.integrated.env.windows`), outside the repo. It works only in VS Code terminals and fails in plain cmd.
10. You only add rows or lines and never edit or delete old ones. Mistakes are corrected by new entries, which preserves the history.
11. A commit is a saved snapshot of the work. A tag is a named label on a commit. `phase-0` points to commit `0875cca`.
12. Any three of these:
    - The race-detector mechanism is unproven.
    - Race tests work only in VS Code terminals.
    - The first Docker command after idle failed twice before working.
    - Increment 6 steps are user-reported only.
    - Learning gap: slices, maps, structs and goroutines (D-027).
    - `requirements.txt` pins only 2 direct packages.

---

## Cheat sheet (from the checkpoint; no KEY_RESULTS file was attached)

1. **Versions:** Go 1.27.2, Python 3.13.7, Git 2.45.2, Docker 28.3.3. pandas 3.0.6, matplotlib 3.11.2.
2. **Outcome:** 12 of 12 criteria PASS. Tag `phase-0` on `0875cca`. Last work commit `baefd89`.
3. **Go and plot:** 2 `httptest` tests, both PASS. The plot has 6 points and the PNG is 28536 bytes.
4. **Race bug:** old gcc 6.3.0 (32-bit MinGW), then MSYS2 gcc 16.2.0 with `cgo.exe: exit status 2`. PATH order was the trigger. It passes 3 of 3 in a VS Code terminal and fails in plain cmd.
5. **Logs and continuity:** decision log 24 rows at RESULT 8 (D-025 to D-027 added later). Experiment log has 3 entries. 11 of 11 continuity paths were found. The context packet was 26,166 chars (about 6,541 tokens).