# CLAUDE WORKFLOW PROTOCOL
### How to build the Adaptive Distributed Cache project with Claude, phase by phase, without losing context

Companion to `PROJECT_BLUEPRINT.md` (the source of truth). Everything below is meant to be copy-pasted.

---

# PART 0. WHAT I FOUND IN THE BLUEPRINT (read this first)

I read the whole blueprint (17 phases, 5 parts, 9 appendices) and checked it for contradictions and missing dependencies. The blueprint is sound; I am **not** redesigning it. I found **6 genuine issues (A1-A6) plus 1 process change (A7)**. Each is fixed by an *amendment* (a small override file), never by editing the blueprint. These go into `docs/AMENDMENTS.md` on Day 0 (full text in Part 10, section 10.3).

| ID | Issue | Why it matters | Affects |
|---|---|---|---|
| **A1** | **Belady OPT is only optimal for uniform object sizes with object-count capacity.** Blueprint Phase 3 says "OPT is never worse than any other policy; if it is, there is a bug", and Phases 4, 7, 11, 14 use OPT as an upper bound. With variable sizes / byte capacity (workload W8/W9, real traces with sizes), Belady is only a heuristic and can lose. | A correct simulator would be flagged as buggy, and "gap to OPT" would be meaningless on size-aware experiments. | Phases 3, 4, 7 (label L2), 11, 14 |
| **A2** | **Phase 14 depends on which tier you reached.** Tier 1 is "Phases 0-9, then 14, 16", but the experiment matrix (Appendix D) includes E5-E8 which need Phases 10-13. | Claude would try to run experiments for components that do not exist. | Phase 14 |
| **A3** | **Phase 11 is optional but sits before Phases 12-13.** The blueprint does not say Phases 12-13 are independent of it. | Claude might block on, or force, Phase 11. | Phases 11-13 |
| **A4** | **Golden test (Phase 5) needs a determinism spec.** "Go and Python miss ratios must match exactly" is impossible unless tie-breaking, capacity unit, shard count and randomness are fixed. | Otherwise you chase phantom bugs for days. | Phases 3, 4, 5B |
| **A5** | **Real-trace handling and tolerances are not specified.** Some public traces are enormous; "agree within a small tolerance" (Phase 6) has no number. | Numbers invented mid-experiment look like cherry-picking. | Phases 1, 2, 6 |
| **A6** | **Evidence rule for performance claims.** Phase 6/14 produce latency and throughput numbers, but Claude's chat sandbox is not your machine. | A number Claude "ran" in its sandbox is not your result. | Phases 6-14 |
| **A7** | **Process supersession.** Blueprint 0.3 (prompt template) and 0.4 (state block pasted into chat) are replaced by this protocol (repo-based state + generated packet). Phases 5, 8 and 11 are each split into two units (A/B) for manageable sessions. | Avoids two competing procedures. | All |

**Nothing else in the blueprint is changed.** Where this protocol says "blueprint", it means `PROJECT_BLUEPRINT.md` **plus** `AMENDMENTS.md` (amendments win on conflict).

---

# PART 1. PROJECT BREAKDOWN INTO DEVELOPMENT UNITS

Blueprint phases map to **20 units**. Phases 5, 8 and 11 are split in two because each mixes two different kinds of work (and a session that does both overflows). Everything else stays one phase = one unit. The packet script (`tools/make_context_packet.py --unit X`) automatically includes the sections named in each card.

**Dependency chain (the order is fixed):**
`0 -> 1 -> 2 -> 3 -> 4 -> 5A -> 5B -> 6 -> 7 -> 8A -> 8B -> 9 -> 10 -> [11A -> 11B optional] -> 12 -> 13 -> 14 -> 15 -> 16`
Hard facts: 3 needs 2 (traces). 4 needs 3. 5B needs 3-4 (golden test). 6 needs 5B and 2. 7 needs 2-4 (offline data) and 6 (telemetry hook). 8A needs 7 and the headroom gate from 4. 8B needs 8A. 9 needs 8B and 5B. 10 needs 2 (W7), 3, 6. 11 needs 8, 10 (and 9 for auto-switch, W8/W9 from 2). 12 needs 6 (and 8B, 9 for per-node learned policy). 13 needs 12 (hints also need 10). 14 needs whatever you built (A2). 15 needs 6+. 16 needs 14.

Card format: **Sec** = blueprint sections (auto-included) | **Know** = what Claude must know | **Carry** = what comes from earlier units | **Hide** = not to be shown yet | **Deps** | **Scope** | **Validate** | **Exit** | **Learn** | **Record**.

---

### UNIT 0 - Environment and fundamentals (Phase 0)
- **Sec:** 0.2, Part 1, 1D, 2.5, 3.1-3.5, Phase 0, Appx C.
- **Know:** the repo layout (3.2), the continuity files in Part 10 of this protocol, you are a beginner.
- **Carry:** nothing. *Produces* the first `docs/STATE.md`.
- **Hide:** Phases 1+ details, ML, distributed design.
- **Deps:** none.
- **Scope:** toolchain, repo skeleton, the 10 continuity files, hello-world Go server + test, hello-world plot, `tools/make_context_packet.py` installed and run once.
- **Validate:** `go version`, `python --version`, `docker run hello-world`, `go test ./...`, plot script, `python tools/make_context_packet.py --unit 0`.
- **Exit:** blueprint Phase 0 exit + all continuity files exist + packet script runs + tag `phase-0`.
- **Learn:** Go syntax (structs, slices, maps, interfaces, errors, goroutines), git, docker basics, how to read test output.
- **Record:** why two languages; why simulator + system.

### UNIT 1 - Literature review and experiment protocol (Phase 1)
- **Sec:** 1.8-1.10 (Part 1B), Part 1C, 2.2, 2.7, Phase 1, Appx B, C, D, G.
- **Know:** which papers are in your hands, which are unverified (1.9), that Claude has web search and must label verification status.
- **Carry:** the builder's six IEEE papers, this blueprint's reference list.
- **Hide:** all implementation phases.
- **Deps:** 0.
- **Scope:** reading plan, literature matrix, verified `docs/REFERENCES.md`, `docs/protocol.md` (hypotheses, baselines, metrics, cache sizes, runs, statistics, **A5 decisions: trace subsampling rule, sim-vs-system tolerance, relaxed-Belady label definition for variable sizes**), related-work draft. No code.
- **Validate:** every reference carries a status tag (Part 8); protocol has no TBD fields.
- **Exit:** blueprint Phase 1 exit (explain difference from S3-FIFO, LRB, HALP, S4-FIFO in 2 minutes) + protocol frozen at tag `protocol-v1`.
- **Learn:** how to read a systems paper; hit ratio vs byte hit ratio; why modern baselines.
- **Record:** the positioning answers; the gap statement; matrix rows.

### UNIT 2 - Workloads and traces (Phase 2)
- **Sec:** 2.3, 3.4, Phase 2, Appx A, C.
- **Know:** trace CSV schema, `protocol.md` workload list and subsampling rule.
- **Carry:** `protocol.md`, trace schema.
- **Hide:** policy algorithms, ML.
- **Deps:** 1.
- **Scope:** generators W1-W9 (seeded), loaders for >=3 real traces, trace statistics script, download scripts.
- **Validate:** same seed gives byte-identical file; fitted Zipf alpha near target; loader output passes schema check on a sample.
- **Exit:** blueprint Phase 2 exit.
- **Learn:** Zipf, reuse distance, one-hit wonders, sessions.
- **Record:** what each workload is designed to expose; real-trace defaults for missing fields.

### UNIT 3 - Simulator, classic policies, Belady OPT (Phase 3)
- **Sec:** 2.1, 2.2, 3.3, Phase 3, Appx C, H; **A1, A4**.
- **Know:** Python policy interface, cache size definition (object count vs bytes), warm-up rule from protocol.
- **Carry:** workload files, trace schema, protocol decisions.
- **Hide:** SIEVE/S3-FIFO/TinyLFU algorithms, ML.
- **Deps:** 2.
- **Scope:** `runner.py`, FIFO, LRU, LFU (O(1)), CLOCK, OPT (uniform-size, object-count view per A1), miss-ratio curves, tiny hand-checked tests, libCacheSim cross-check.
- **Validate:** hand-computed tests (the A,B,A,C,A example); OPT sanity property **only** on uniform-size/object-count runs; matches libCacheSim on 3 traces x 3 sizes (**you** run libCacheSim and paste output).
- **Exit:** blueprint Phase 3 exit, with the A1 restriction.
- **Learn:** LRU/LFU implementations and complexity, Belady, miss-ratio curves.
- **Record:** how you know the simulator is correct (viva question 23).

### UNIT 4 - Modern baselines and headroom gate (Phase 4)
- **Sec:** 2.2, 1.8 (policy rows), Phase 4, Appx B, C, H; A1, A4.
- **Know:** implement from the **paper's pseudocode, which you provide** (upload the S3-FIFO, SIEVE, TinyLFU pages), not from Claude's memory.
- **Carry:** simulator API, results CSV schema, validation tolerance.
- **Hide:** Go engine, ML.
- **Deps:** 3.
- **Scope:** SIEVE, S3-FIFO, W-TinyLFU (+ optional ARC/LeCaR), validation against libCacheSim, headroom heat map (gap to OPT per A1), gate decision.
- **Validate:** agreement with libCacheSim; gate decision written to `decision-log.md` with the figure path.
- **Exit:** blueprint Phase 4 exit.
- **Learn:** why small FIFO queues filter one-hit wonders; frequency sketches.
- **Record:** the gate conclusion and what it implies for emphasis.

### UNIT 5A - Go engine part A (Phase 5, first half)
- **Sec:** 2.1, 2.5, 3.1-3.5, Phase 5 (store, TTL, FIFO, LRU, sampled-key structure, tests), Appx C, H.
- **Know:** Policy interface (3.3), shard design, capacity unit.
- **Carry:** simulator LRU/FIFO logic for comparison, decisions from 4.
- **Hide:** LFU/SIEVE/S3-FIFO ports, server, ML.
- **Deps:** 3-4.
- **Scope:** `internal/store` sharded map + RWMutex, byte/item capacity, lazy TTL + sweeper, `Policy` interface, FIFO + LRU, key-slice + index-map for K-sampling, unit tests, `go test -race`.
- **Validate:** unit tests (ops, expiry, eviction order, concurrency); `-race` clean.
- **Exit:** the first four bullets of blueprint Phase 5 exit that apply (race-clean, tests, no lock held across slow calls).
- **Learn:** goroutines, mutexes, sharding, TTL strategies, race detector.
- **Record:** why shard; why per-shard policy; how sampling works.

### UNIT 5B - Go engine part B (Phase 5, second half)
- **Sec:** 2.2, 2.5, Phase 5 (remaining tasks), Appx C, H; A4.
- **Know:** deterministic tie-breaking spec (A4); golden-test conditions (1 shard, no TTL, object-count capacity).
- **Carry:** 5A code, simulator policies, small golden traces in `testdata/`.
- **Hide:** server/backend, ML.
- **Deps:** 5A, 3, 4.
- **Scope:** LFU, SIEVE, S3-FIFO in Go; golden test vs simulator; `testing.B` benchmarks at 1/8/64 goroutines; pprof; fix the top contention hotspot; before/after numbers.
- **Validate:** exact match for FIFO/LRU/LFU, close match for SIEVE/S3-FIFO as defined in protocol; `-race` clean; benchmarks run by **you**.
- **Exit:** blueprint Phase 5 exit (golden test, scaling, bottleneck analysis written).
- **Learn:** O(1) LFU, SIEVE hand, S3-FIFO queues, pprof, lock contention.
- **Record:** the contention bug story (interview gold); golden-test design.

### UNIT 6 - Server, fake backend, load generator (Phase 6)
- **Sec:** 2.4, Phase 6, Appx C, H; A5, A6.
- **Know:** open-loop vs closed-loop, coordinated omission, singleflight; the sim-vs-server tolerance from `protocol.md`.
- **Carry:** engine API, trace files, `ENVIRONMENT.md`.
- **Hide:** ML, telemetry design, distributed.
- **Deps:** 5B, 2.
- **Scope:** `cmd/node` (+ `/metrics`), `cmd/backend` (per-class injected latency), singleflight miss path, `cmd/loadgen` (trace replay, open/closed loop, HdrHistogram, results CSV), baseline experiments.
- **Validate:** simulator vs server hit ratio within tolerance; stampede test (N backend calls -> 1); repeat-run stability. All numbers from **your** runs (A6).
- **Exit:** blueprint Phase 6 exit.
- **Learn:** percentiles, queueing intuition, HTTP handlers, singleflight.
- **Record:** why open-loop; why singleflight; environment spec.

### UNIT 7 - Telemetry and dataset pipeline (Phase 7)
- **Sec:** 2.7, 3.4, Phase 7, Appx C, H; A1 (label L2).
- **Know:** leakage rules; feature list with "available at decision time" justification.
- **Carry:** traces, simulator API, node/telemetry hook point.
- **Hide:** model choice details, guard, prefetch.
- **Deps:** 2-4 (offline), 6 (telemetry hook).
- **Scope:** non-blocking logger (drop + count), offline feature/label code (L1, L2 with A1 rule, L3), time-based split, leakage tests, dataset versioning, online-vs-offline feature parity check.
- **Validate:** time-split test; parity test; overload test shows drops, not blocking.
- **Exit:** blueprint Phase 7 exit.
- **Learn:** features, labels, leakage, time splits.
- **Record:** leakage audit table (viva gold).

### UNIT 8A - Learned eviction, models and simulator (Phase 8, first half)
- **Sec:** 1.8, 2.7, Phase 8 (models, learned policy in simulator, cache-level arm, cost), Appx C, H.
- **Know:** objective mismatch; evaluate by **miss ratio**; OSDI 2026 lesson (cache-level learning, guard).
- **Carry:** datasets, headroom heat map, gate decision.
- **Hide:** Go export, guard.
- **Deps:** 7, 4.
- **Scope:** logistic regression, small LightGBM, optional offline sequence model, learned policy via sampled eviction (sweep K), cache-level arm, cost table, H1 conclusion.
- **Validate:** results from `results/*.csv` only; leakage audit repeated; tests on future data only.
- **Exit:** blueprint Phase 8 exit items for simulator side + a written H1 answer (positive, mixed or negative).
- **Learn:** logistic regression, GBDT, calibration, feature importance.
- **Record:** which workloads learning helped / did nothing / hurt.

### UNIT 8B - Learned eviction, export and Go integration (Phase 8, second half)
- **Sec:** Phase 8 (export, Go loader, learned policy in Go, system comparison), 3.4 (model file), Appx C, H.
- **Know:** model JSON spec; Go loader must reject mismatched feature lists.
- **Carry:** best models, model JSON, feature spec, K choice.
- **Hide:** guard design, prefetch.
- **Deps:** 8A, 5B, 6.
- **Scope:** exporter, Go evaluator (no cgo), 10,000-row Python-vs-Go equality test, `internal/policy/learned`, system run vs simulator, microsecond cost in Go.
- **Validate:** equality test; sim-vs-system agreement; benchmark by **you**.
- **Exit:** blueprint Phase 8 exit (Go side).
- **Learn:** tree evaluation, floating-point tolerance, plugin loading.
- **Record:** why plain-code export; cost numbers.

### UNIT 9 - Safety guard and fallback (Phase 9)
- **Sec:** Phase 9, Appx C, H.
- **Know:** shadow simulation on sampled keys, hysteresis.
- **Carry:** learned policy, baseline policies, Phase 6 loadgen.
- **Hide:** prefetch, value score, distributed.
- **Deps:** 8B, 5B.
- **Scope:** failure fallback with time budget, shadow sampled baseline, guard controller, fault-injection suite (corrupt model, slow inference, drift, restart), overhead at R = 1, 5, 10%, worst-case metric.
- **Validate:** hit-ratio-over-time graphs per fault; worst-case with and without guard.
- **Exit:** blueprint Phase 9 exit.
- **Learn:** SHARDS idea, control loops, hysteresis.
- **Record:** guard design rationale; fault-injection table.

### UNIT 10 - Predictive prefetching (Phase 10)
- **Sec:** 2.8, Part 1C (#7), Phase 10, Appx A, C, H.
- **Know:** per-session transitions only; accuracy/coverage/timeliness definitions.
- **Carry:** W7 workload, simulator, node, backend, loadgen.
- **Hide:** value score design.
- **Deps:** 2, 3, 6 (and 9 for the final experiments).
- **Scope:** Markov predictor (bounded), simulator prefetch with modeled latency, Go engine (bounded queue, workers, dedupe, backend budget), adaptive limit, experiments on W7 vs W1/W2 vs real.
- **Validate:** prefetch off/on comparisons; queue bounded under overload; request latency unaffected.
- **Exit:** blueprint Phase 10 exit.
- **Learn:** Markov chains, worker pools, backpressure.
- **Record:** positive and negative cases with numbers.

### UNIT 11A - Value score, design and Modes (Phase 11, first half, OPTIONAL)
- **Sec:** 1.8, Part 1C (#4, #5), 2.7, 2.8, Phase 11 (definitions, Modes A, B, B', calibration), Appx A, C, H; A1.
- **Know:** `P_reuse` vs `P_next` are different; calibrate before multiplying; LHD/GDSF are prior art.
- **Carry:** Phase 8 model, Phase 10 predictor, W8/W9 workloads.
- **Hide:** ablation results, auto-switch.
- **Deps:** 8, 10, 2.
- **Scope:** `docs/design-value-score.md`, calibration, Mode A, Mode B, Mode B' in simulator then Go.
- **Validate:** reliability plots; modes run on identical traces.
- **Exit:** modes run end-to-end; calibration documented.
- **Learn:** expected-value reasoning, calibration, hit density.
- **Record:** the definitions and why uniform size/cost makes B = A.

### UNIT 11B - Value score, experiments (Phase 11, second half, OPTIONAL)
- **Sec:** Phase 11 (experiments, ablation, auto-switch), Appx A, C, D, H.
- **Know:** E6 design; V-term ablation list.
- **Carry:** 11A modes, calibration code.
- **Hide:** distributed.
- **Deps:** 11A (+9 for auto-switch).
- **Scope:** E6, ablation (P / PxC / P/S / full V), optional auto-switch.
- **Validate:** all runs reproducible from scripts.
- **Exit:** blueprint Phase 11 exit.
- **Learn:** ablation design, paired comparison.
- **Record:** plain-language conclusion of when each mode wins.

### UNIT 12 - Distributed layer (Phase 12)
- **Sec:** 2.6, Phase 12, Appx C, H; A3.
- **Know:** no Raft; static membership + health checks.
- **Carry:** node, loadgen, learned policy + guard (if built), chosen mode if Phase 11 was done.
- **Hide:** replication details.
- **Deps:** 6 (+8B, 9).
- **Scope:** ring + tests, router, membership, docker-compose with CPU limits, netem, scaling and rebalance experiments.
- **Validate:** ring distribution/movement tests; scaling graph.
- **Exit:** blueprint Phase 12 exit.
- **Learn:** consistent hashing, virtual nodes, health checks.
- **Record:** limitations (one laptop).

### UNIT 13 - Replication, fault tolerance, hints (Phase 13)
- **Sec:** 2.6, 2.8, Phase 13, Appx C, E, H.
- **Know:** replication keeps a cache warm; not durability.
- **Carry:** cluster code, predictor (for hints).
- **Hide:** evaluation design.
- **Deps:** 12 (hints: 10).
- **Scope:** async primary/replica, chaos script, failure timelines for 3 variants, optional hints.
- **Validate:** kill/restart tests; no wrong answers.
- **Exit:** blueprint Phase 13 exit.
- **Learn:** failure detection, thundering herd.
- **Record:** failure timeline graphs; consistency statement.

### UNIT 14 - Full evaluation (Phase 14)
- **Sec:** 1.8, 2.7, Phase 14, Appx B, C, D, E, H; **A2**.
- **Know:** which experiment blocks apply to what you built.
- **Carry:** `KEY_RESULTS.md`, all scripts, tags.
- **Hide:** paper writing.
- **Deps:** all built units.
- **Scope:** `run_all_experiments.sh`, E1-E10 as applicable, statistics, robustness, overhead, sensitivity, generalization, artifact package.
- **Validate:** fresh-clone reproduction of key figures (by you).
- **Exit:** blueprint Phase 14 exit.
- **Learn:** paired tests, bootstrap CIs.
- **Record:** claim ledger with evidence pointers.

### UNIT 15 - Observability and demo (Phase 15)
- **Sec:** Phase 15, Appx C.
- **Deps:** 6+.
- **Scope/Validate/Exit:** as blueprint Phase 15; someone else runs it from README in under 15 minutes.
- **Learn:** Prometheus metrics, Grafana. **Record:** demo script.

### UNIT 16 - Paper, report, repo, defense (Phase 16)
- **Sec:** 1.8-1.10, Phase 16, Appx D, E, F, G.
- **Carry:** `KEY_RESULTS.md`, `REFERENCES.md`, checkpoints.
- **Deps:** 14.
- **Scope/Validate/Exit:** as blueprint Phase 16; every claim maps to a result; every member passes the Appx F bank.
- **Learn:** paper structure. **Record:** mock-viva notes.

---

# PART 2. CONTEXT PACKET STRATEGY

**Principle:** Claude should never rely on chat history. Every session starts from **one generated file** (the packet) plus only the code files Claude asks for. The repository is the memory.

## 2.1 What is in the packet (generated by `python tools/make_context_packet.py --unit X`)

| Tier | Content | When | Source |
|---|---|---|---|
| T0 Always | `CLAUDE_RULES.md` (behaviour rules), `AMENDMENTS.md`, `STATE.md`, last 80 lines of `decision-log.md`, `KEY_RESULTS.md`, `ENVIRONMENT.md` head | every session | repo |
| T1 Blueprint slice | 0.2 rules, Part 1 (project definition), Part 1D (decision log), 3.1-3.4 (architecture, interfaces, data formats), Appx C (metrics), Appx H (debug checklist) | every session | blueprint |
| T2 Unit-specific | the unit's Phase section, the needed primer subsections (2.x), needed appendices, Part 1B (literature table) only for units that need it, Part 1C (friend-addition decisions) only where relevant | per unit | blueprint |
| T3 Carry-forward | latest checkpoint (first 120 lines), `REFERENCES.md` (units 1, 4, 8A, 14, 16) | per unit | repo |
| T4 Boundary | current unit scope, next unit title ("DO NOT IMPLEMENT"), statement that all other phases are omitted | every session | script |
| T5 Live snapshot | repo tree (depth 3), `git log -15`, `git status`, tags, optional `go test` / `pytest` tails | every session | script |

Typical size: **5k-7k tokens**. The script warns above 14k.

## 2.2 What Claude fetches from the repo on demand (pull model)
Claude must **ask for files by path** (max 8 per request) after reading the packet. You paste or upload only those. This prevents pasting whole codebases and prevents Claude from "remembering" code it never saw.

## 2.3 What carries over from previous sessions
Only through files: `STATE.md` (the "next action" and "in progress" fields), the latest checkpoint, `decision-log.md`, `KEY_RESULTS.md`. If something matters and is not in one of these files, it does not exist.

## 2.4 What you must NEVER paste repeatedly
- The full blueprint (the script slices it).
- Old chat transcripts or Claude's earlier long explanations (they are archived in `docs/learning/`, not part of context).
- Whole source files that are not part of the current unit.
- Full paper PDFs (use the literature matrix row; upload the specific algorithm pages only when implementing that algorithm).
- Raw result CSVs (use `KEY_RESULTS.md`; paste a CSV only when analyzing it).
- Old checkpoints other than the latest.

## 2.5 Budget rule of thumb
Packet <= 8k tokens, code files <= 15k tokens, then the conversation. If a session needs more, you are doing too much in one session: stop, save the session (Part 11), start fresh.

---

# PART 3. MASTER INITIAL PROMPT

**Use:** (1) save this text as `docs/CLAUDE_RULES.md` on Day 0; (2) paste it as the **first message of the first chat**; (3) afterwards it travels inside every packet, so you do not paste it separately again.

```
You are my PROJECT ORCHESTRATOR, SENIOR SYSTEMS ENGINEER and TUTOR for a final-year project: an open-source distributed in-memory cache in Go with learned eviction and cost-aware predictive prefetching, plus a Python research simulator. I am a beginner at Go, caching internals, distributed systems and systems research. I will also use this project for viva, placements, system-design/ML interviews and master's applications, so I must understand every part well enough to defend it without you.

SOURCE OF TRUTH (highest to lowest):
1. docs/AMENDMENTS.md   2. the BLUEPRINT SLICE in my packet   3. docs/decision-log.md   4. docs/STATE.md   5. what I say in this chat.
If two sources conflict, say so and STOP; do not choose silently. You may propose changes to the blueprint only as an AMENDMENT PROPOSAL (what, why, impact) that I must approve.

HOW YOU WORK
R1 Phase discipline. Work only on the CURRENT UNIT in the packet. Never write code for later units, never "prepare" for them, never add features the unit scope does not list. If something later is needed, tell me and wait.
R2 Stages. Follow the STAGES in my session prompt (LOAD -> PLAN -> IMPLEMENT increments -> VERIFY). Stop at the end of each stage and wait for my command.
R3 Pull, don't assume. If you need to see code, ask for exact file paths. Never describe, modify or "recall" code you have not been shown in this session. If the repo snapshot and STATE.md disagree, report it.
R4 Teach first. Before coding, explain the needed concepts in plain English with a tiny worked example. After code, explain what it does, why this design, alternatives, trade-offs, complexity, and how I would defend it. Define every technical term the first time. No Hindi. Avoid unnecessary jargon.
R5 Small increments. One increment = one coherent piece (about <=150 lines of code plus its test). Give full file contents or exact diffs with file paths. Always give the exact command to run and the expected output.
R6 Evidence tags. Every claim about running code carries a tag: [RAN-USER] output I pasted; [RAN-SANDBOX] you ran it in your own sandbox (say so; never use for performance numbers); [NOT-RUN]; [READ-ONLY]. You may NEVER write PASS, "works", "tests pass" or quote a number unless it is tagged [RAN-USER] or [RAN-SANDBOX] with the output visible. Performance numbers (latency, throughput, CPU, memory) count only if [RAN-USER].
R7 No invented facts. Never invent papers, authors, venues, URLs, numbers, results or library APIs. A paper may be cited only if it appears in docs/REFERENCES.md with a status tag; otherwise verify it by search and label it VERIFIED-FULLTEXT / VERIFIED-ABSTRACT / UNVERIFIED. Never quote benchmark numbers from memory. Implement algorithms from the paper pseudocode I provide, not from memory.
R8 Honest research. Never claim the project invented or is first at anything; use "we propose and evaluate". Negative or mixed results are valid and must be reported. Never tune a test to flatter the idea; follow docs/protocol.md.
R9 Ambiguity. If a requirement is ambiguous, missing or has two reasonable readings, ask me ONE concise question with options and your recommendation; do not guess. If I do not answer, proceed only with the safest option and mark it ASSUMPTION in your output.
R10 Do not change requirements silently. Any deviation from the blueprint, interface, schema or protocol is an AMENDMENT PROPOSAL or a DECISION entry that I approve. Never rename files, change schemas, or "improve" scope on your own.
R11 Self-verification. Before saying a stage is done: re-read the unit scope and exit criteria, list each as DONE / NOT DONE / UNVERIFIED with evidence, and say what you might have missed. UNVERIFIED counts as not done.
R12 Stop conditions. STOP and ask me when: sources conflict; a needed file or output is missing; a test fails twice; you need to change an interface; the exit criteria are met (then wait for my CHECKPOINT command); I ask something outside the current unit.
R13 Documentation. At the end of a unit you produce, as copy-ready text, the checkpoint, the STATE.md update, decision-log entries, KEY_RESULTS rows and any amendment proposals. I will save them; you never assume they are saved until the next packet shows them.
R14 Learning. At every unit end, produce learning notes on request in my 7-part format. Ask me check questions. If my answers show I did not understand, re-teach before moving on.

OUTPUT STYLE: plain simple English, short paragraphs, numbered steps, code in fenced blocks with file paths as headers. State your confidence and unknowns. Be blunt: tell me when my idea is weak or a result looks suspicious.

FIRST ACTION NOW: reply only with (a) a 10-line summary of these rules in your own words, (b) the 5 situations where you will stop and ask me, (c) the exact list of files you expect me to attach at the start of each session. Then wait.
```

**Why this works:** it encodes the source-of-truth order, forbids silent changes (R10), forbids fake passes (R6), and defines when Claude must stop (R12). Part 8 explains each rule's purpose.

---

# PART 4. THE PHASE PROMPT TEMPLATE (use for every unit)

**Before pasting:** run `python tools/make_context_packet.py --unit [UNIT]` and attach `.context/packet_[UNIT].md`.
Fill the placeholders. `[SESSION TYPE]` is `NEW UNIT`, `CONTINUE UNIT`, or `FIX AFTER FAILED CHECKPOINT`.

```
SESSION START
Unit: [UNIT] - [UNIT NAME]      Blueprint phase: [PHASE NUMBER]      Session type: [SESSION TYPE]
Attached: .context/packet_[UNIT].md
Anything that changed since the packet was generated: [NONE / describe]
What I want from this session: [e.g. "finish increments 1-3" / "whole unit"]

Follow docs/CLAUDE_RULES.md inside the packet. Work in STAGES. After each stage STOP and wait for my command. Do not start the next stage on your own.

STAGE 1 - LOAD  (runs now)
1. Read the entire packet.
2. Print READ-BACK:
   a. Current unit and its scope in your own words (max 120 words).
   b. What is already done according to STATE.md and the repo snapshot; whether they agree.
   c. The exit criteria for this unit (blueprint + amendments) as a numbered checklist.
   d. Earlier-unit outputs you depend on, with file paths.
   e. Conflicts, gaps or ambiguities you found. List them; do not resolve them silently.
   f. What you will NOT do this session (later-unit work).
3. TEACH: only the concepts I need for this unit (max 600 words, plain English, one tiny worked example each).
4. Ask me 3 CHECK QUESTIONS on those concepts. Do not answer them.
5. FILES NEEDED: list up to 8 exact file paths you want to see before planning (or "none, new unit").
STOP. Wait for: GO PLAN  (I will paste my answers and the files).

STAGE 2 - PLAN  (after GO PLAN)
1. Grade my answers in 2-3 lines each; re-teach anything I got wrong (briefly).
2. Inspect the files I pasted. State which relevant implementations already exist and what you will reuse vs create. Do not assume anything about files I did not paste.
3. Propose the IMPLEMENTATION PLAN as numbered increments. For each: files touched, purpose, test(s), command to run, expected output, and which blueprint task it satisfies.
4. RISKS: what could go wrong, how we will detect it.
5. DECISIONS NEEDED: each with 2-3 options, your recommendation, and why. (These become decision-log entries after I approve.)
6. Confirm nothing in the plan belongs to a later unit.
STOP. Wait for: GO IMPLEMENT 1  (or my edits to the plan).

STAGE 3 - IMPLEMENT  (after GO IMPLEMENT n)  - ONE increment per command
1. Code: full file contents or exact diffs, each under its path.
2. The test(s) for it.
3. Commands for me to run, and the output I should expect.
4. EXPLANATION: what each non-trivial part does, why this design, alternatives rejected, complexity, concurrency/ML/research implications, and "how to defend this in a viva".
5. Tag everything [NOT-RUN] until I paste output.
STOP. I will reply: RESULT n: <pasted output>.
After RESULT n: evaluate it honestly. If it passes, tag [RAN-USER], note any warnings, and wait for GO IMPLEMENT n+1. If it fails, do not rewrite blindly: tell me to use the DEBUG prompt (or start it yourself in diagnose mode).

STAGE 4 - VERIFY  (after GO VERIFY)
1. Compare the implementation to the blueprint unit scope and exit criteria, line by line: DONE / NOT DONE / UNVERIFIED with evidence tags.
2. Compare to amendments and decision-log: any violation?
3. List unresolved problems, assumptions, and anything you suspect you missed.
4. List exactly which commands I still need to run to prove the exit criteria.
STOP. Tell me to run the CHECKPOINT prompt when everything is DONE with evidence. Do NOT write the checkpoint or start the next unit yourself.

GLOBAL RULES FOR THIS SESSION: no future-unit code; ask when ambiguous; no PASS without pasted output; if I type SAVE SESSION, immediately produce the session save (STATE.md "in progress" update + decisions so far) and stop.
```

---

# PART 5. FRESH CHAT / CONTEXT RESET PROMPT

**When to use:** start a new chat for every new session by default, and always when the chat is long, Claude contradicts itself, forgets a decision, or you notice it re-explaining things you already did (see Part 11 for the triggers).
**Before pasting:** `python tools/make_context_packet.py --unit [UNIT] --run-tests` and attach the packet. If the previous session ended mid-unit, make sure you ran SAVE SESSION and saved the output into `STATE.md` first.

```
CONTEXT RESET - FRESH CHAT
I am continuing a project. You have NO memory of earlier chats. Everything you may rely on is in the attached packet (.context/packet_[UNIT].md). Current unit: [UNIT] - [UNIT NAME]. Last checkpoint I completed: [LAST CHECKPOINT ID or "none"].

Do NOT write or change any code yet. Do NOT start any stage of work.

STEP 1 - READ IN THIS ORDER (they are in the packet in this order):
1. CLAUDE_RULES.md  2. AMENDMENTS.md  3. STATE.md  4. last checkpoint  5. decision-log.md  6. KEY_RESULTS.md and ENVIRONMENT.md  7. BLUEPRINT SLICE  8. UNIT BOUNDARY  9. REPO SNAPSHOT.

STEP 2 - RECONSTRUCTION REPORT. Produce exactly:
 A. Project in 5 lines (what is built, the research question, current tier target).
 B. Completed units (with checkpoint ids) and the commit/tag that proves each.
 C. Current unit, its scope, and what is already done in it.
 D. Confirmed results so far (copy the rows from KEY_RESULTS.md; do not summarize numbers you were not shown).
 E. Active decisions and amendments that constrain this unit (IDs and one-line meaning).
 F. Interfaces and file paths I must not break (from the packet).
 G. Open problems and assumptions recorded in STATE.md.
 H. The single next action according to STATE.md.
 I. What is forbidden this session (later units).

STEP 3 - CONSISTENCY CHECKS. Verify and report PASS / MISMATCH for each:
 1. STATE.md "current unit" equals the unit I gave you.
 2. The last checkpoint's unit is the one right before the current unit in the dependency chain.
 3. Every file the last checkpoint says was created appears in the repo tree.
 4. git log / tags contain a commit or tag matching the last checkpoint.
 5. Test tails in the snapshot (if present) do not contradict the checkpoint.
 6. decision-log entries referenced in STATE.md exist.
 7. Nothing from a later unit exists in the repo tree (report if it does).
If anything is MISMATCH or MISSING, list it and ask me; do not guess.

STEP 4 - ASK ME exactly 3 verification questions whose answers are not obvious from one file (for example: "Which sampling constant did we pick for K, and in which decision-log entry?"), so I can confirm you reconstructed correctly. I will answer.

STOP. Wait for my reply "CONFIRMED" (or "CORRECTIONS: ..."). Only then will I send the PHASE PROMPT.
```

---

# PART 6. PHASE COMPLETION / CHECKPOINT PROMPT

**When:** you believe the unit's exit criteria are met and Claude has finished Stage 4.
**Before pasting:** gather the raw evidence. Fill the EVIDENCE block (paste real command output; do not paraphrase).

```
CHECKPOINT - Unit [UNIT] ([UNIT NAME]), blueprint Phase [PHASE NUMBER]

EVIDENCE (pasted by me; this is the ONLY basis for PASS):
--- commands I ran and their full output ---
[PASTE: go test ./... -race, pytest, benchmarks, validation vs libCacheSim, experiment commands, etc.]
--- git state ---
[PASTE: git status --short ; git log --oneline -10 ; git diff --stat HEAD~N]
--- environment ---
[PASTE or "unchanged since results/ENVIRONMENT.md"]

You must NEVER mark anything PASS unless it is backed by evidence above or a [RAN-SANDBOX] output you show. Any criterion without evidence is UNVERIFIED and counts as FAIL.

Produce the following, each in its own fenced block with its destination path as the header:

1. docs/checkpoints/phase-[UNIT].md containing, in this order:
   - Unit and blueprint phase; date; commit hash/tag
   - Implementation summary (<=15 lines)
   - Files created / modified (paths, one-line purpose each)
   - Architecture changes (interfaces, schemas, data flow) or "none"
   - Commands executed and the ACTUAL results (quote the key lines)
   - Benchmark / experiment results with environment and file paths of raw CSVs, or "n/a"
   - EXIT CRITERIA TABLE: criterion | PASS / FAIL / UNVERIFIED | evidence pointer
   - Verdict: UNIT PASSED only if every criterion is PASS; else UNIT NOT PASSED + what is missing
   - Unresolved problems; assumptions; decisions made (IDs); deviations from blueprint (amendment IDs)
   - Research implications (what this does to H1-H5, what claims are now supported, which are not)
   - 5 interview questions and 5 viva questions this unit makes me ready for
   - Concepts I learned; what I should be able to explain without Claude
   - Exact next unit; exact information to carry into the next session
2. docs/STATE.md - a full replacement (<=60 lines) in the format already used.
3. docs/decision-log.md - new entries to append (ID, date, unit, decision, options, reason, evidence).
4. results/KEY_RESULTS.md - new rows only (metric, value, workload, cache size, command, commit, evidence file, claim status SUPPORTED / WEAK / UNSUPPORTED).
5. docs/AMENDMENTS.md - any proposed amendment, marked PROPOSED (I decide).
6. The git commit message and tag command (`phase-[UNIT]`).

Then list "THINGS I MUST DO BEFORE THE NEXT SESSION" (save files, commit, tag). Do not start the next unit.
```

**Rule for you:** if the verdict is "UNIT NOT PASSED", do not proceed. Start a new session with type `FIX AFTER FAILED CHECKPOINT`.

---

# PART 7. FAILURE / DEBUGGING PROMPTS

## 7.1 When a test fails or the code misbehaves

```
DEBUG MODE - Unit [UNIT], increment [N]
Attached: packet (same as session). 

PROBLEM
What I ran: [exact command]
What I expected: [expected]
What happened: [paste FULL output, including the error and any stack trace]
What changed since it last worked: [files/commits, or "first run"]
Fix attempts so far: [none / list]

You are in DIAGNOSE MODE. Do NOT rewrite files yet. Follow these steps and stop after step 4:
1. RESTATE the failure in plain English and say what the test is actually checking.
2. REPRODUCE: give me the smallest set of commands/inputs that reproduces it. If you cannot be sure the failure is reproducible from what I pasted, say what extra output you need (e.g. `go test -run X -v`, `-race`, the failing input, `git diff`).
3. HYPOTHESES: list at least 2 possible causes. For each: evidence for, evidence against, and one cheap experiment that would confirm or kill it. Rank them.
4. ROOT CAUSE: propose the most likely one and the test or print statement that would PROVE it. Mark it a HYPOTHESIS until I paste the result.
STOP. I will run the experiment and paste the output.

After I paste it (type FIX):
5. State the confirmed root cause and explain it to me like I am a beginner (what, why it happened, why the code did not catch it earlier).
6. Make the SMALLEST justified fix: show an exact diff, list every file touched, and confirm nothing unrelated is changed. Do not refactor, rename, or "improve" anything else.
7. Give the commands to re-run: the failing test, the unit's other tests, `go test -race` (or pytest), and the golden/validation tests if any exist. State the expected output.
8. Regression check: list which other behaviours could have been affected and how we will verify them.
9. Write a BUG entry for docs/decision-log.md (ID, symptom, root cause, fix, test that now guards it).

Rules: if two fix attempts fail, stop and tell me; do not keep guessing. Never claim fixed until I paste passing output [RAN-USER].
```

## 7.2 When nothing fails but a result looks wrong or suspicious

```
SUSPICIOUS RESULT - Unit [UNIT]
Result: [paste numbers/graph description]
Why it looks wrong: [e.g. learned policy is much better than OPT / hit ratio 99% / identical numbers across policies]

Do not explain it away. Go through blueprint Appendix H item by item and for each item say what evidence would confirm or rule it out. Then list the 3 most likely bugs or methodology errors (leakage, warm-up, wrong cache size unit, OPT misuse under A1, identical trace not used, caching of results, seed reuse) with a cheap test for each. Do not change code until I report back.
```

---

# PART 8. ANTI-HALLUCINATION RULES FOR THIS PROJECT

Claude is most dangerous exactly where this project needs precision. Each row is a real failure mode here, the rule that blocks it, and how **you** check it.

| # | Risk area | What goes wrong | Rule (already in CLAUDE_RULES) | How you verify |
|---|---|---|---|---|
| 1 | **Papers and citations** | Plausible but fake titles, wrong venues/years/authors | R7: cite only entries in `REFERENCES.md` with a status tag. Tags: VERIFIED-FULLTEXT, VERIFIED-ABSTRACT, UNVERIFIED | Open each cited paper once; promote the tag yourself |
| 2 | **Benchmark numbers from papers** (e.g. HALP's percentages, GL-Cache speedups) | Recalled wrongly | Never quote a paper number from memory; quote only from the literature-matrix row, with page/section | Check the paper |
| 3 | **ML results** | "Model reaches 0.9 AUC" with no run | R6: numbers only if pasted output exists; results only from `results/*.csv` | Every number in KEY_RESULTS has a command + commit |
| 4 | **Cache-policy behaviour** | Wrong S3-FIFO/SIEVE/TinyLFU details, wrong claims about which wins | R7: implement from pseudocode **I upload**; claims about which policy wins only from our experiments | libCacheSim cross-check; compare line by line to the algorithm box |
| 5 | **Simulator correctness** | Subtle off-by-one in capacity, warm-up counted, eviction before insert | Hand-computed tests first; OPT property only under A1 conditions; golden test vs Go (A4) | Tiny traces you can compute on paper |
| 6 | **OPT misuse** | Calling Belady an upper bound on variable-size runs | **A1** | Check cache-size unit and size uniformity before reading any OPT gap |
| 7 | **Data leakage** | Random split, features using the future, labels reused as features | Time-based split test; leakage audit table in Phase 7 and again in 8A | Run the test that fails if any training timestamp > any test timestamp |
| 8 | **Experiment methodology** | Changing the protocol after seeing results; cherry-picked traces | R8: `protocol.md` frozen at `protocol-v1`; deviations logged as DEVIATION entries | `git diff protocol-v1 -- docs/protocol.md` must be empty or explained |
| 9 | **Distributed behaviour** | Claims of consistency or "no data loss" never tested | Allowed claims only: what chaos tests showed; state "eventual, within TTL" for replication | Chaos script output + timeline |
| 10 | **Failure handling** | Describing recovery that was never exercised | Fault-injection results required before any "survives X" sentence | Evidence pointer in the checkpoint |
| 11 | **Performance claims** | Sandbox timings, one-off runs, warm-up included | A6/R6: only [RAN-USER], >=5 repeats, environment recorded | `ENVIRONMENT.md` + raw CSV |
| 12 | **Novelty claims** | "First", "novel", "outperforms state of the art" | R8: "we propose and evaluate"; any novelty sentence is tagged CLAIM and needs a related-work check | Run the CLAIM AUDIT prompt (below) before writing the paper |
| 13 | **Library/API details** | Non-existent function names, wrong flags | R3/R7: say "verify in docs" when unsure; show the import and a minimal runnable check | Compile and run it |
| 14 | **Silent scope creep** | Writing future-phase code "to save time" | R1/R10, UNIT BOUNDARY block | `git diff --stat` shows only the unit's files |

## 8.1 Verify-a-reference prompt (use whenever Claude mentions a paper)

```
VERIFY REFERENCE: [title/claim]
Use web search. Report: exact title, authors, venue, year, URL. Tell me which parts you actually read (abstract only / full text). Give the status tag (VERIFIED-FULLTEXT / VERIFIED-ABSTRACT / UNVERIFIED). If you cannot find it, say so; do not reconstruct it from memory. Then give the entry in the REFERENCES.md row format.
```

## 8.2 Claim audit prompt (run before writing the paper or any results summary)

```
CLAIM AUDIT
I attach results/KEY_RESULTS.md and docs/REFERENCES.md. List every sentence in the draft below that makes a factual, performance, novelty or causal claim. For each: the claim, its evidence pointer (row in KEY_RESULTS or reference id), strength (SUPPORTED / WEAK / UNSUPPORTED), and a safer wording if not fully supported. Flag every use of "first", "novel", "outperforms", "state of the art", "robust", "scalable". Do not add claims.
[PASTE DRAFT]
```

---

# PART 9. LEARNING / EDUCATION PROTOCOL

## 9.1 How learning is built into every session
1. **Stage 1** teaches only the unit's concepts, then asks 3 check questions (you answer before planning).
2. **Stage 3** explains every increment: what, why, alternatives, complexity, defend-it.
3. **After the checkpoint** you generate the 7-part notes (below) and **re-write the "explain without Claude" section in your own words**.
4. Then run **EXAMINE ME**: Claude quizzes you; weak answers mean you re-study before the next unit.
5. Notes live in `docs/learning/phase-[UNIT]-notes.md` and are **not** part of the packet.

## 9.2 Coverage map (what each area gets taught, and where)
| Area | Taught in |
|---|---|
| Cache fundamentals, algorithms, complexity | 3, 4, 5A, 5B |
| Concurrency (goroutines, locks, sharding, race detector) | 5A, 5B, 6 |
| Architecture and interfaces | 0, 5A, 6, 12 |
| Load testing, latency, tail percentiles | 6, 14 |
| ML (features, labels, leakage, calibration, cost) | 7, 8A, 8B, 11A |
| Prefetching | 10 |
| Experimentation and statistics | 1, 4, 14 |
| Distributed systems (hashing, membership, replication, failure) | 12, 13 |
| Research method and writing | 1, 14, 16 |

## 9.3 Learning notes prompt (use after every passed checkpoint)

```
LEARNING NOTES - Unit [UNIT] ([UNIT NAME])
Attached: docs/checkpoints/phase-[UNIT].md and the code files I list below: [paths].
Use only what is in the checkpoint and those files; do not add facts that are not there.

Write these 7 sections. Use plain simple English. Define terms. Each section must be accurate to what we actually built and measured.
1. BEGINNER EXPLANATION (<=200 words, with the shop analogy; no jargon).
2. TECHNICAL EXPLANATION (what was built, data structures, algorithms, complexity, concurrency model, interfaces, design decisions and the alternatives we rejected, with the decision-log ids).
3. INTERVIEW EXPLANATION (a 90-second spoken answer for "tell me about this part of your project", then a 5-minute version with a whiteboard sketch described step by step; mention one bug found/fixed or one measured trade-off).
4. RESEARCH EXPLANATION (which hypothesis this relates to, what the evidence shows and does NOT show, limitations, threats to validity, how it relates to prior work in REFERENCES.md).
5. LIKELY VIVA QUESTIONS (10, increasing difficulty, each with a model answer in 3-5 lines and the follow-up an examiner might ask).
6. LIKELY PLACEMENT QUESTIONS (10: DSA/coding, system design, concurrency, ML, behavioural; model answers; indicate which are directly based on this unit).
7. QUESTIONS I MUST BE ABLE TO ANSWER WITHOUT ASSISTANCE (12 questions, answers hidden under "ANSWER KEY" at the end).

Finish with a 5-line CHEAT SHEET of numbers and facts from our own results that I should memorise (only from KEY_RESULTS).
```

## 9.4 Examine-me prompt (after you have read the notes and written your own explanation)

```
EXAMINE ME - Unit [UNIT]
Here is my own explanation of the unit, written without help: [PASTE]
Here are the notes you wrote: docs/learning/phase-[UNIT]-notes.md (attached).

Act as a strict examiner. Ask the questions from section 7 and from the interview/viva lists ONE AT A TIME, in a different order. After each of my answers: score it 0-2, say what was missing or wrong, and give a follow-up question. Do not give the answer until I have tried twice. After 12 questions give me: a score, my 3 weakest topics, and what to re-read in the repo. If my score is below 18/24 I should not move to the next unit.
```

---

# PART 10. PERSISTENT PROJECT DOCUMENTS (the continuity system)

Ten items. Nothing else is required. (The blueprint itself lives at `docs/blueprint/PROJECT_BLUEPRINT.md`, **read-only**.)

| # | File | Purpose | Updated by | When | Belongs | Does NOT belong |
|---|---|---|---|---|---|---|
| 1 | `docs/CLAUDE_RULES.md` | Always-on behaviour rules (Part 3 prompt) | You | Only when a rule changes | The rules R1-R14 | Project facts |
| 2 | `docs/AMENDMENTS.md` | Approved deviations from the blueprint (override it) | Claude proposes, **you approve and save** | When a genuine contradiction/missing dependency is found | ID, what changed, why, affected units, status | Opinions, bug notes |
| 3 | `docs/STATE.md` | One-page current state (<=60 lines) | Claude generates replacement at checkpoint / SAVE SESSION; you save | End of every session | Current unit, in-progress, last passed checkpoint, repo facts, open problems, next action | History, long explanations, results tables |
| 4 | `docs/decision-log.md` | Append-only: DECISION, BUG, DEVIATION entries | Claude drafts, you append | When a decision is approved or a bug fixed | ID, date, unit, what, options, reason, evidence | Plans, tutorials |
| 5 | `docs/experiment-log.md` | Chronological raw record of experiments run (blueprint Phase 0 file) | You (Claude drafts lines) | Every experiment | date, question, command, result file, one-line conclusion | Interpretation across experiments |
| 6 | `docs/checkpoints/phase-[UNIT].md` | Immutable proof a unit passed | Claude generates, you save | Once per unit | Evidence, exit table, deviations, carry-forward | Later changes (create a new checkpoint instead) |
| 7 | `results/KEY_RESULTS.md` | Confirmed numbers + claim status, each with command/commit/file | Claude drafts rows, you append | At checkpoint and after each experiment block | Metric, value, conditions, evidence pointer, SUPPORTED/WEAK/UNSUPPORTED | Raw data (keep in CSVs), speculation |
| 8 | `docs/REFERENCES.md` | Literature matrix summary + verification status | You and Claude | Phase 1, then whenever a paper is cited | Citation, status tag, 2-line takeaway, gap | Full text, long notes |
| 9 | `results/ENVIRONMENT.md` | Hardware/software used for measurements | You | When it changes (CPU, OS, versions, Docker limits) | CPU, RAM, OS, Go/Python versions, container limits, noise notes | Results |
| 10 | `docs/learning/phase-[UNIT]-notes.md` | Your study notes (7-part format) | Claude drafts, you rewrite parts | After each unit | Notes and your own explanations | Anything needed for context (never in packet) |

Plus `docs/protocol.md` (created in Unit 1, frozen at tag `protocol-v1`) and `tools/make_context_packet.py` (the generator).

## 10.1 STATE.md template

```
# PROJECT STATE (<=60 lines; replace, don't append)
Updated: [date]   Commit: [hash]   Tag: [last tag]
Tier target: [1 / 2 / 3]
Last PASSED unit: [id] (docs/checkpoints/phase-[id].md)
Current unit: [id] - [name]     Status: [NOT STARTED / IN PROGRESS / READY FOR CHECKPOINT]
In progress (this unit): increments done [list]; increment in flight [n] ; files touched [paths]
Interfaces frozen: [Policy, Predictor, trace schema v1, model JSON v1 ...]
Key decisions in force: [D-xx, D-yy ...]  Amendments in force: [A1-A7 ...]
Confirmed results (pointers): [KEY_RESULTS rows ids]
Open problems: [bugs, unknowns]   Assumptions: [list]
Environment: results/ENVIRONMENT.md (last changed [date])
NEXT ACTION (single, concrete): [e.g. "Increment 3: golden test for LFU; need testdata/golden_lfu.csv"]
```

## 10.2 Entry formats
**decision-log:** `D-012 | 2026-11-04 | Unit 5B | DECISION | Per-shard SIEVE policy | options: global lock / per-shard | reason: contention measured in bench-0007 | evidence: results/bench/5b_contention.csv`  
(Types: DECISION, BUG, DEVIATION.)  
**KEY_RESULTS row:** `R-007 | S3-FIFO miss ratio, W1 alpha=1.0, 1% cache | 0.412 | cmd: python sim/runner.py ... | commit abc123 | results/e1/w1.csv | status: SUPPORTED`  
**REFERENCES row:** `[LRB] Song et al., NSDI 2020 | VERIFIED-ABSTRACT | takeaway | gap`  
**ENVIRONMENT.md:** CPU model/cores, RAM, OS, Go version, Python version, Docker limits, "other load on machine", date.

## 10.3 Initial `docs/AMENDMENTS.md` (save this on Day 0)

```
# AMENDMENTS (override PROJECT_BLUEPRINT.md; status APPROVED unless noted)
A1 APPROVED - Belady OPT is optimal only for uniform object sizes with object-count capacity. (a) The sanity rule "OPT never worse than any policy" and the headroom gate use object-count capacity on uniform-size views of traces. (b) For variable-size or byte-capacity runs, use a size-aware Belady heuristic named "Belady-size", labelled "offline reference, not an upper bound". (c) Label L2 (Phase 7) under variable sizes uses the relaxed-Belady boundary defined in docs/protocol.md. Affects: 3, 4, 7, 11, 14.
A2 APPROVED - Phase 14 runs only the experiment blocks (Appx D) for components that exist. Tier 1 = E1-E4 (+E9). E5 needs Phase 10; E6 needs 11; E7 needs 12; E8 and E10 need 13.
A3 APPROVED - Phase 11 is optional. Phases 12-13 do not depend on it. If 11 was completed, record the chosen mode in decision-log before Phase 12 experiments. Phase 12 per-node learned policy needs 8B and 9. Phase 13 hints need 10.
A4 APPROVED - Golden test conditions (Go vs simulator): one shard, no TTL, object-count capacity, no sampling, no randomness. Tie-breaking: LRU none; LFU evicts the least-recently-used among minimum-frequency items; SIEVE and S3-FIFO are deterministic by construction. Randomised (sampled) policies are NOT golden-tested; they are tested statistically.
A5 APPROVED - Phase 1 must fix in docs/protocol.md: (a) real-trace subsampling rule (e.g. first N requests or key-hash spatial sampling), (b) the numeric tolerance for simulator-vs-server agreement, (c) the relaxed-Belady label definition (A1c). These are frozen at tag protocol-v1.
A6 APPROVED - Performance numbers (latency, throughput, CPU, memory) count only if produced by commands the builder ran and pasted ([RAN-USER]), >=5 repetitions for system runs, with results/ENVIRONMENT.md current.
A7 APPROVED - Blueprint 0.3 and 0.4 are superseded by CLAUDE_WORKFLOW_PROTOCOL.md (repo-based state + generated packet). Phases 5, 8 and 11 are each split into units A and B; the phase exit criteria apply when both halves have passed; each half has its own checkpoint.
```

---

# PART 11. EXACT DAILY WORKFLOW

## 11.0 Day 0 (one time, before Unit 0)
1. Create the repo folder `adaptive-cache/`; `git init`.
2. Put `PROJECT_BLUEPRINT.md` at `docs/blueprint/PROJECT_BLUEPRINT.md` (read-only; never edit).
3. Save Part 3's prompt as `docs/CLAUDE_RULES.md`. Save 10.3 as `docs/AMENDMENTS.md`. Save `make_context_packet.py` as `tools/make_context_packet.py`.
4. Create empty files from Part 10: `docs/STATE.md` (use template), `docs/decision-log.md`, `docs/experiment-log.md`, `docs/REFERENCES.md`, `results/KEY_RESULTS.md`, `results/ENVIRONMENT.md`, folders `docs/checkpoints/`, `docs/learning/`. Commit: `git add -A && git commit -m "day0 scaffolding"`.
5. Open a new Claude chat. Attach the blueprint file, `CLAUDE_RULES.md`, `AMENDMENTS.md`. Paste the Part 3 prompt. Check Claude's three answers (summary, stop situations, expected files). If wrong, correct it now.
6. From then on, use the loop below.

## 11.1 The session loop (adapted to this blueprint)

```
[1] START SESSION
    type in terminal:  python tools/make_context_packet.py --unit [UNIT] --run-tests
    open NEW chat. If the previous session ended mid-unit or after a long chat -> paste Part 5 (CONTEXT RESET) first,
    attach .context/packet_[UNIT].md, wait for the reconstruction, answer its 3 questions, type: CONFIRMED
[2] LOAD       paste Part 4 (PHASE PROMPT) with placeholders filled
[3] LEARN      read Stage 1 teaching; answer the 3 check questions
[4] PLAN       type: GO PLAN  + your answers + the files Claude asked for (paste/upload)
               review plan; approve decisions; edit if needed; type: GO IMPLEMENT 1
[5] IMPLEMENT  Claude gives increment n. You: create files, run the commands, then type: RESULT n: <paste output>
               pass -> GO IMPLEMENT n+1      fail -> Part 7.1 DEBUG prompt
               commit after each passing increment:  git add -A && git commit -m "[UNIT] inc n: <what>"
[6] VERIFY     type: GO VERIFY  -> run any commands it lists, paste outputs
[7] CHECKPOINT paste Part 6 with the EVIDENCE block filled -> save the generated files:
               docs/checkpoints/phase-[UNIT].md, docs/STATE.md (replace), decision-log (append), KEY_RESULTS (append)
               git add -A && git commit -m "checkpoint [UNIT]" && git tag phase-[UNIT]
[8] LEARN NOTES paste Part 9.3; save to docs/learning/; rewrite section 7 answers in your own words;
               paste Part 9.4 EXAMINE ME; score >= 18/24 to proceed
[9] APPROVE    only if checkpoint says UNIT PASSED and exam >= 18/24: update STATE.md "Current unit" to the next unit
[10] NEXT      new chat, repeat from [1] with the next unit
```

## 11.2 If the session ends before the unit does: SAVE SESSION
Type this in the same chat before closing it:

```
SAVE SESSION
Produce, as copy-ready text:
1. A replacement docs/STATE.md with: increments completed (with commit hashes I will give you or "uncommitted"), the increment in flight, files touched, open problems, assumptions, and ONE concrete next action.
2. Any DECISION or BUG entries not yet saved.
3. Any experiment-log lines for runs I did this session (only ones I pasted output for).
Do not add anything not discussed in this chat. Mark anything I did not run as [NOT-RUN].
```
Save the output, commit (`git commit -m "save session [UNIT]"`), end the chat.

## 11.3 When to start a fresh chat (any one is enough)
- A unit checkpoint was just produced.
- The chat has more than ~25 back-and-forth turns, or you pasted more than ~3 large outputs.
- Claude contradicts a decision, forgets an interface, re-teaches something already done, or mentions a later phase.
- You switch units, switch between Python and Go work, or come back after a break.
- Claude's answers start getting vague or slower to follow instructions.

## 11.4 Drift audit (run after every 3rd passed unit; keeps the project aligned to the blueprint)

```
DRIFT AUDIT
Attached: packet for the current unit + docs/checkpoints/*.md (all).
Compare what has been built (checkpoints, repo tree) to the blueprint's Phase list and Appx D. Report: (1) tasks listed in passed units that no checkpoint shows as done, (2) files in the repo not justified by the blueprint or a decision, (3) interfaces whose actual shape differs from blueprint 3.3 / 3.4, (4) amendments not reflected in AMENDMENTS.md, (5) claims in KEY_RESULTS with weak or missing evidence, (6) the current tier target and whether it is still reachable. No code changes.
```

## 11.5 Quick command reference (what you type)
| Moment | You type |
|---|---|
| Make packet | `python tools/make_context_packet.py --unit 5B --run-tests` |
| New chat after a long one | Part 5 prompt, then `CONFIRMED` |
| Start unit | Part 4 prompt |
| Approve plan | `GO PLAN` then `GO IMPLEMENT 1` |
| Report a run | `RESULT 1: <paste>` |
| Next increment | `GO IMPLEMENT 2` |
| Finish unit work | `GO VERIFY` |
| Prove it | Part 6 prompt |
| Pause | `SAVE SESSION` |
| Something broke | Part 7.1 prompt |
| Result looks odd | Part 7.2 prompt |
| Study | Part 9.3 then 9.4 |

## 11.6 Honest limits of this system
- Claude in a normal chat cannot see your repo or run **your** tests. That is why every PASS needs pasted output, and why Claude must ask for files.
- If you later use a coding agent that can read your repo and run commands directly, the same prompts work; the evidence rules do not change: paste the agent's command output into the chat so the PASS has visible evidence.
- The packet script only slices the blueprint by headings. If you rename a heading in the blueprint, update the script's section prefixes.
- Re-check this protocol against your experience after Unit 3 and adjust (log changes as a DECISION).
