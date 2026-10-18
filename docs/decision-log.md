# DECISION LOG (append only)
Format: ID | date | unit | DECISION/BUG/DEVIATION | what | options | reason | evidence
D-001 | 2026-10-11 | 0 (seeded from blueprint Part 1D) | DECISION | Two tracks: Python/Go simulator for research, Go system for realism | not enumerated in blueprint | Simulator runs thousands of experiments fast; system proves latency, concurrency and failure behaviour. Cross-check them against each other. | blueprint Part 1D (design choice, not yet tested)

D-002 | 2026-10-11 | 0 (seeded from blueprint Part 1D) | DECISION | Language for cache: Go | not enumerated in blueprint | Goroutines, simple networking, easy deployment, good performance. | blueprint Part 1D (design choice, not yet tested)

D-003 | 2026-10-11 | 0 (seeded from blueprint Part 1D) | DECISION | Language for ML and analysis: Python | not enumerated in blueprint | pandas, scikit-learn, LightGBM, matplotlib. | blueprint Part 1D (design choice, not yet tested)

D-004 | 2026-10-11 | 0 (seeded from blueprint Part 1D) | DECISION | Model deployment: plain-code export (logistic weights or tree dump) evaluated in Go | not enumerated in blueprint | No cgo, no runtime dependency, microsecond inference. | blueprint Part 1D (design choice, not yet tested)

D-005 | 2026-10-11 | 0 (seeded from blueprint Part 1D) | DECISION | Model family: logistic regression first, then gradient-boosted trees | not enumerated in blueprint | Fast, explainable. Deep sequence models only as an offline comparison, never in the hot path. | blueprint Part 1D (design choice, not yet tested)

D-006 | 2026-10-11 | 0 (seeded from blueprint Part 1D) | DECISION | Eviction candidates: sampled eviction (score K random items, evict lowest) | not enumerated in blueprint | Scoring every item on every eviction is too slow. This is how Redis approximates LRU. | blueprint Part 1D (design choice, not yet tested)

D-007 | 2026-10-11 | 0 (seeded from blueprint Part 1D) | DECISION | Membership: static node list + heartbeats (optionally hashicorp/memberlist) | not enumerated in blueprint | Raft is a research project of its own and not our contribution. | blueprint Part 1D (design choice, not yet tested)

D-008 | 2026-10-11 | 0 (seeded from blueprint Part 1D) | DECISION | Key distribution: consistent hashing with virtual nodes | not enumerated in blueprint | Minimal key movement on node change. | blueprint Part 1D (design choice, not yet tested)

D-009 | 2026-10-11 | 0 (seeded from blueprint Part 1D) | DECISION | Replication: asynchronous primary to replica | not enumerated in blueprint | Cache data is rebuildable; availability matters more than strict consistency. | blueprint Part 1D (design choice, not yet tested)

D-010 | 2026-10-11 | 0 (seeded from blueprint Part 1D) | DECISION | Stampede control: singleflight on misses | not enumerated in blueprint | One backend fetch per key at a time. | blueprint Part 1D (design choice, not yet tested)

D-011 | 2026-10-11 | 0 (seeded from blueprint Part 1D) | DECISION | Evaluation: real traces + synthetic, paired comparisons, worst-case metric | not enumerated in blueprint | Matches how recent top papers evaluate. | blueprint Part 1D (design choice, not yet tested)

D-012 | 2026-10-11 | 0 | DECISION | Go module path is github.com/tanmay2205/adaptive-cache/cache; the module root is cache/ (plan item D1) | (a) github.com/tanmay2205/adaptive-cache/cache; (b) adaptive-cache/cache, local-only; (c) example.com/adaptive-cache/cache | Project is meant to be open source, so a real path avoids rewriting imports later. ASSUMPTION: the GitHub repo will be named adaptive-cache. | cache/go.mod shows this module line; commit 73135ac [RAN-USER]

D-013 | 2026-10-11 | 0 | DEVIATION | Extra folder not in blueprint 3.2: hello server lives in cache/cmd/hello/ (plan item D2) | (a) cache/cmd/hello; (b) cache/cmd/node; (c) cache/internal/hello | cmd/node is reserved for the real node. Keep-or-remove of cmd/hello is decided when the real node server is built (Unit 6). | go test -v: 2 tests PASS; curl.exe: /ping 200 pong, /nope 404; commit 73135ac [RAN-USER]

D-014 | 2026-10-11 | 0 | DECISION | Hello plot script and CSV live in sim/analysis/; output PNG is committed in results/smoke/ (plan item D3) | (a) sim/analysis plus results/smoke; (b) everything in sim/analysis; (c) scripts/ | sim/analysis is the blueprint home for plotting scripts; results/smoke keeps non-experiment output apart from real results. | script printed: wrote results\smoke\hello_plot.png (6 points, 28536 bytes); user screenshot matches the CSV values; commit af7188d [RAN-USER]

D-015 | 2026-10-11 | 0 | DECISION | README stubs in cache/, sim/, ml/, deploy/ and scripts/; .gitkeep files kept (plan item D4) | (a) .gitkeep only; (b) stubs in 5 top-level folders; (c) stubs in every folder | Meets the README-stubs requirement without about 25 near-empty files. | commit ac18fe4, 5 files created [RAN-USER]

D-016 | 2026-10-11 | 0 | DEVIATION | Extra file not in blueprint 3.2: requirements.txt at the repo root, pinned to pandas==3.0.6 and matplotlib==3.11.2 only (plan item D5) | (a) none; (b) root file pinned to the two direct dependencies | Reproducible Python environment from day one. Known limit: helper packages (numpy and others) are not pinned. | pip install --dry-run -r requirements.txt reported all requirements already satisfied; commit d893215 [RAN-USER]

D-017 | 2026-10-11 | 0 | DECISION | Race-detector toolchain: MSYS2 UCRT64 gcc 16.2.0 at C:\msys64\ucrt64\bin\gcc.exe, selected with go env -w CC=... (user-level Go setting; PATH and C:\MinGW untouched) (plan item D7a) | (a) install a 64-bit gcc and set CC; (b) defer to Unit 5A; (c) run race tests in a Linux container | Old C:\MinGW gcc 6.3.0 is 32-bit (mingw32) and failed with "64-bit mode not compiled in". Go docs note (found by search, not re-verified for Go 1.27) says -race on Windows needs mingw-w64 runtime version 8 or later. The setting lives outside the repo, so other machines need their own 64-bit gcc. | gcc -dumpmachine = x86_64-w64-mingw32; libsynchronization.a found; go test -race -count=1 ./... printed ok twice with exit code 0 [RAN-USER]

D-018 | 2026-10-11 | 0 | BUG | First go test -race after installing the MSYS2 gcc failed with "runtime/cgo: cgo.exe: exit status 2". Later go build -race -x runtime/cgo and two go test -race -count=1 runs passed with no settings changed. Cause NOT identified. | n/a | Recorded as unexplained. If it recurs, capture the output of go test -race -count=1 -x ./... and diagnose from that. | RESULT 5b (failure), RESULT 5c and 5d (passes) [RAN-USER]

D-019 | 2026-10-11 | 0 | DECISION | Docker is required in Unit 0 (blueprint Phase 0 and protocol Validate list). The DAY0_START_HERE option to postpone Docker was not used (plan item D6) | (a) fix now; (b) postpone with a logged deviation | Blueprint and protocol outrank DAY0_START_HERE. | docker run hello-world printed "Hello from Docker!" on the second attempt. The first attempt failed because the Docker engine pipe was not found; hypothesis: Docker Desktop was still starting (not confirmed). [RAN-USER]

D-020 | 2026-10-11 | 0 | DECISION | Teach Go fundamentals inside the increments that use them; goroutines, channels and mutexes are taught in Unit 5A (plan item D8) | (a) inside increments; (b) a separate no-code tour now | Protocol coverage map teaches concurrency in Units 5A, 5B and 6. This is a narrower reading of the blueprint Phase 0 "Learn first" list. | process decision; no run evidence

D-021 | 2026-10-11 | 0 | DECISION | Logs seeded: decision-log gets one row per Part 1D row (D-001 to D-011) plus the unit-0 rows; experiment-log gets one smoke-test entry labelled as not an experiment (plan items D9 and D10) | (a) one row for all of Part 1D; (b) header only for the experiment log | Per-row IDs let later work cite single decisions; the smoke entry exercises the log format. | process decision; no run evidence

D-022 | 2026-10-18 | 0 | DEVIATION | Date correction. The log is append-only, so no earlier row is edited. Rows D-001 to D-021 and the 2026-10-11 smoke-test entry in experiment-log.md were all stamped 2026-10-11 by the assistant. That stamp came from a GMT timestamp in a curl response and is not reliable. Authoritative dates are the git commit dates: e66320f 2026-10-11 (scaffolding); 8520dd9, ac18fe4, 73135ac 2026-10-12 (increments 1, 3, 4); af7188d, d893215, f7bfcce 2026-10-18 (increments 7 and 8). Rows D-001 to D-011 were written and committed on 2026-10-18. The smoke test was run after commit 73135ac and committed on 2026-10-18. Exact decision dates for D-012 to D-021 were not recorded; use the commit hashes in their evidence fields. | (a) leave the rows and add this correction; (b) edit the dates in place in a visible fix commit | Keeps the log append-only. Commit dates are recorded by git and cannot be mistyped. | git log --format="%h %ad %s" --date=short output, and a count showing all 21 rows carry 2026-10-11 [RAN-USER]


