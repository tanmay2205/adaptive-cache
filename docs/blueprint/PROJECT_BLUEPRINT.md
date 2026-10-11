# PROJECT BLUEPRINT
## Adaptive Distributed Cache with Learned Eviction and Cost-Aware Predictive Prefetching

Version 1.0 | Master roadmap, phase by phase, from zero to final product

---

# PART 0. HOW TO USE THIS DOCUMENT

## 0.1 Who this is for
- **The builder** is a student building a distributed system and an ML system for the first time. Assume no prior experience with Go, caching internals, distributed systems or systems research.
- **The AI assistant** reading this file is the builder's tutor and pair-programmer. Treat this file as the single source of truth for scope, design decisions and order of work.

## 0.2 Rules for the AI assistant (read before answering anything)
1. **Teach, then code.** For every phase, first explain the concept in plain English with a small example, then give code.
2. **Small, runnable steps.** Give code one file or one function at a time. Every piece must come with (a) the exact command to run it, (b) the expected output, (c) a test.
3. **Explain every part in a defendable way.** After code, explain: what it does, why it is designed this way, what the alternatives were, what the trade-offs are, and how the builder would defend it in front of a professor or interviewer.
4. **No fake novelty, no fake citations.** Never say the project "invented" something. Never invent papers, numbers or URLs. If unsure whether a paper or number is real, say so and tell the builder to verify it.
5. **Honest results.** If learning does not beat a simple heuristic on some workload, that is a valid result and must be reported, not hidden.
6. **Do not skip phases or jump ahead.** Each phase has exit criteria. Do not start a phase until the previous one's exit criteria pass.
7. **Keep a Project State block** (template in 0.4) and update it at the end of every phase.
8. **Plain simple English.** Define every technical term the first time it appears. No Hindi mixed in. Avoid unnecessary jargon.
9. **Flag shortcuts.** If a simplification is made (for example, running 3 nodes on one laptop), state it as a limitation to include in the report.

## 0.3 Per-phase prompt template (copy-paste to start a phase)
> We are starting **Phase N: <name>** of PROJECT_BLUEPRINT.md. Here is my Project State: <paste>. Please (1) explain the concepts I need in plain English, (2) show the file-by-file plan, (3) give me the code in small runnable steps with tests, (4) explain every part and how I would defend it, (5) tell me the exit-criteria checks, and (6) give me the updated Project State block.

## 0.4 Project State block (paste into every new chat)
```
PROJECT STATE
Current phase: 
Phases completed (with exit criteria passed): 
Repo layout as of now: 
Key numbers so far (miss ratios, latencies, model accuracy): 
Decisions changed from the blueprint (and why): 
Open problems / bugs: 
Next task: 
```

## 0.5 Reading order
Part 1 (what we build and why) -> Part 2 (concepts from zero) -> Part 3 (architecture, repo, interfaces) -> Part 4 (the phases) -> Part 5 (appendices: workloads, metrics, experiments, risks, defense questions, references).

---

# PART 1. PROJECT DEFINITION

## 1.1 One-paragraph description
A cache keeps popular data in fast memory so an application does not ask the slow database every time. This project builds an **open-source distributed in-memory cache in Go** and studies, with honest measurement, whether machine learning can improve two decisions: **(1) what to remove when the cache is full (eviction)** and **(2) what to load early before anyone asks (prefetching)**. It compares everything against strong, modern, non-learning baselines, measures the real cost of running the model (CPU, memory, tail latency), and always falls back safely to a simple policy if the model is slow, wrong or broken.

## 1.2 The shop analogy (use it when explaining to anyone)
A small shelf near the door (cache, fast, tiny) and a big storeroom at the back (database, slow, huge). The shopkeeper (our system) decides what stays on the shelf. Eviction = which item to take off the shelf when it is full. Prefetching = fetching an item from the storeroom before the customer asks for it. A **hit** = the item is on the shelf. A **miss** = we must walk to the storeroom.

## 1.3 Research question
Under which workload conditions do learned eviction and cost-aware predictive prefetching reduce miss ratio and tail latency compared with strong modern heuristic baselines, and what computational, memory and network overhead do they add?

Note the framing: it is *when and at what cost*, never "AI is better".

## 1.4 Hypotheses (tested, not assumed)
- **H1.** A learned eviction policy reduces miss ratio over the best heuristic baseline on some workloads (those with patterns a heuristic cannot capture), and does not help on others.
- **H2.** Predictive prefetching reduces misses and p99 latency when requests have predictable follow-on relationships (for example product -> reviews), and increases waste when they do not.
- **H3.** A unified value score (one score deciding both eviction and prefetch admission) wastes less cache space and fewer prefetches than separate rules, especially with variable object sizes and miss costs.
- **H4.** The overhead of model inference stays small enough (microseconds per decision, negligible throughput loss) to be worth the gain.
- **H5.** A safety guard keeps the worst-case result close to the baseline even when the model is wrong.

## 1.5 Contributions we may honestly claim (after evidence)
1. An open, reproducible, working distributed cache in Go with pluggable policies, trace replay and a benchmark toolkit.
2. A fair comparison of learned vs modern heuristic policies, including worst-case robustness and measured overhead.
3. A joint design where prefetching and eviction share one value score, evaluated against separate rules (Mode A vs Mode B).
4. A safety guard (shadow simulation + automatic fallback) and its evaluation under injected failures.
5. A distributed evaluation: node failure, scaling, hot keys, and cross-node access patterns.

Wording rule for every document: "we propose and evaluate", never "we invented" or "first to".

## 1.6 Explicit non-goals (say no to these)
- Beating Redis or Memcached on raw speed.
- Writing a production-grade Raft implementation.
- A fancy web UI. A basic Grafana dashboard is enough.
- Deep learning (LSTM/Transformer) in the cache's hot path.
- Claiming results that apply to hyperscale production systems.

## 1.7 Scope tiers (stop at any tier and still have a complete project)
- **Tier 1, Minimum (complete project):** simulator + modern baselines + single-node Go cache + benchmark harness + learned eviction with safe fallback + honest evaluation. (Phases 0-9, then 14, 16.)
- **Tier 2, Strong:** add predictive prefetching and the 3-node distributed cache with failure handling. (Phases 10, 12, 13.)
- **Tier 3, Full:** add the unified value score, mode switching, cross-node pattern sharing, dashboard. (Phases 11, 15 and optional parts of 13.)

---

# PART 1B. POSITIONING AGAINST EXISTING WORK

## 1.8 What exists (bibliographic details seen in papers the builder holds or in the OSDI 2026 paper's reference list; still open each paper and check details before citing)

| Work | What it does | Why it matters here |
|---|---|---|
| LRU, LFU, FIFO, CLOCK | Classic rules | Baselines |
| ARC (FAST 2003), LeCaR (HotStorage 2018), CACHEUS (FAST 2021) | Adaptive or learning-flavoured eviction by tuning between recency and frequency | Baselines and background |
| LHD (NSDI 2018) | Evicts by "hit density" (hits per space-time) | **The value-score idea has roots here** |
| GDSF (Cherkasova 1998) | Cost, size and frequency aware eviction | Another root of the value score |
| TinyLFU / W-TinyLFU | Frequency sketch-based admission, used in Caffeine/Ristretto | Strong baseline |
| S3-FIFO (SOSP 2023), SIEVE (NSDI 2024) | Very simple FIFO-based policies that match or beat complex ones | **Mandatory baselines** |
| LRB (NSDI 2020) | Learned eviction approximating Belady, for CDN caches | Base paper for learned eviction |
| HALP (NSDI 2023) | Learned preference layered on a heuristic, deployed at YouTube | Justifies "learning on top of a safe heuristic" |
| GL-Cache (FAST 2023) | Group-level learning; far higher throughput than object-level learning | Overhead argument |
| 3L-Cache (FAST 2025) | Low-overhead object-level learned eviction | Strongest learned baseline in simulation |
| S4-FIFO / Learning-Augmented Heuristics (OSDI 2026) | Learns cache-level parameters of S3-FIFO once, offline; very robust and fast | **Main threat and main design lesson** |
| Catcher+ (IEEE Trans. on Computers 2024) | DRL picks LRU vs LFU probability; real cloud block traces; CloudSim simulation | Closest published work in the builder's paper set |
| Hashemi et al., ICML 2018 | LSTM learned prefetching (hardware access patterns) | Prefetching background |
| Glider (Shi et al., MICRO 2019) | Deep learning for hardware cache replacement | Accuracy-vs-cost argument |
| SHARDS (FAST 2015) | Cheap miss-ratio estimation by sampling keys | Used for our shadow simulation |

**Key lesson from OSDI 2026 (read that paper fully):** learning one decision per object on every miss tends to suffer from objective mismatch (a small prediction error does not mean fewer misses), instability and overhead. Learning to configure a simple fast heuristic, periodically and off the hot path, was more robust. Our design must therefore (a) include modern heuristic baselines, (b) keep the model off the critical path where possible, (c) include a safety guard, and (d) treat "learning does not help here" as a legitimate outcome.

## 1.9 Items to verify before citing (they came from a friend's summary document, not opened by the AI)
- HALP's reported numbers (about 9.1% fewer missed bytes at peak, about 1.8% extra CPU). Verify in the HALP paper.
- DEAP Cache (arXiv 2009.09206), "A Joint Learning Approach to Hardware Caching and Prefetching" (arXiv 2510.10862). Verify they exist and say what the summary claims.
- Hawkeye (ISCA 2016), consistent hashing (Karger et al., STOC 1997), Raft (Ongaro and Ousterhout, ATC 2014). Verify details.

## 1.10 What we do NOT claim
- We are not first to use learning in caching.
- The value score (probability x miss cost / size) is related to hit-density and GDSF ideas. Our claim, if the data supports it, is narrower: using one such score for *both* eviction and prefetch admission in a distributed software cache, and measuring it against separate rules.

---

# PART 1C. DECISIONS ON THE FRIEND'S ADDITIONS DOCUMENT

The friend's `project_summary.pdf` proposes nine additions. Decisions:

| # | Addition | Decision | Where |
|---|---|---|---|
| 1 | Benchmark toolkit | **Accept (core).** Expanded: trace replay, open-loop load, HdrHistogram latency. | Phases 2, 6 |
| 2 | Safe fallback to LRU | **Accept (core).** Expanded into a full safety guard. | Phase 9 |
| 3 | Model cost measurement | **Accept (core).** Per-decision time, CPU, memory, throughput impact. | Phases 8, 14 |
| 4 | Unified value score | **Accept as main idea, with corrections.** Roots in LHD/GDSF must be cited. Needs variable size/cost workloads or it collapses into plain probability. Needs sampled eviction to be affordable. | Phase 11 |
| 5 | Mode A vs Mode B | **Accept.** The experiment that decides whether #4 matters. | Phase 11 |
| 6 | Failure and replication | **Accept (core).** Be honest: for a cache, replication protects availability and avoids a backend stampede after a node loss; it is not about durability. | Phase 13 |
| 7 | Self-adjusting prefetch limit | **Accept (cheap add-on).** | Phase 10 |
| 8 | Sharing patterns between machines | **Accept as optional extension.** Real distributed problem: related keys land on different nodes. | Phase 13 |
| 9 | Auto-switch between modes | **Accept as optional, implemented via the shadow-simulation machinery** from the safety guard. | Phases 9, 11 |

Also changed from the friend's document:
- Added modern baselines (S3-FIFO, SIEVE, W-TinyLFU) that the document lacked. LRU and LFU alone are not an acceptable baseline set today.
- ONNX is **not** the default. Export tree models or logistic regression as plain Go code instead.
- A "simulator first, system second" order was added, so research results do not depend on the Go system being finished.
- Prefetch learning must use a **session or client id**; otherwise interleaved clients corrupt the "what follows what" statistics.

---

# PART 1D. DECISION LOG (design choices and the reason for each)

| Decision | Choice | Reason (defend it with this) |
|---|---|---|
| Two tracks | Python/Go **simulator** for research, Go **system** for realism | Simulator runs thousands of experiments fast; system proves latency, concurrency and failure behaviour. Cross-check them against each other. |
| Language for cache | Go | Goroutines, simple networking, easy deployment, good performance. |
| Language for ML and analysis | Python | pandas, scikit-learn, LightGBM, matplotlib. |
| Model deployment | Plain-code export (logistic weights or tree dump) evaluated in Go | No cgo, no runtime dependency, microsecond inference. |
| Model family | Logistic regression first, then gradient-boosted trees | Fast, explainable. Deep sequence models only as an offline comparison, never in the hot path. |
| Eviction candidates | Sampled eviction (score K random items, evict lowest) | Scoring every item on every eviction is too slow. This is how Redis approximates LRU. |
| Membership | Static node list + heartbeats (optionally hashicorp/memberlist) | Raft is a research project of its own and not our contribution. |
| Key distribution | Consistent hashing with virtual nodes | Minimal key movement on node change. |
| Replication | Asynchronous primary -> replica | Cache data is rebuildable; availability matters more than strict consistency. |
| Stampede control | singleflight on misses | One backend fetch per key at a time. |
| Evaluation | Real traces + synthetic, paired comparisons, worst-case metric | Matches how recent top papers evaluate. |

---

# PART 2. CONCEPTS FROM ZERO (the primer)

Read this once. Every phase assumes it. Each item: plain meaning + tiny example + why it matters here.

## 2.1 Cache basics
- **Cache:** small fast storage in front of big slow storage. *Example:* RAM in front of a database.
- **Hit / miss:** found in cache / not found. **Hit ratio** = hits / requests. **Miss ratio** = 1 - hit ratio.
- **Eviction:** removing an item to make room. The rule used is the **eviction policy**.
- **Working set:** the set of items actively used in a period. If the cache is bigger than the working set, almost everything hits and policies barely matter. If much smaller, the policy matters a lot.
- **Miss penalty:** extra time a miss costs. **Average access time = hit_ratio x hit_time + miss_ratio x miss_time.** A 1% hit-ratio gain matters only if misses are expensive.
- **TTL (time to live):** an item expires after a set time. Implement lazily (check when accessed) plus a background sweep.
- **Cold start / warm-up:** a fresh cache is empty and misses a lot. Always exclude warm-up from measurements.

## 2.2 Eviction policies you must understand
- **FIFO:** evict the oldest inserted. Simple, ignores usage.
- **LRU:** evict the least recently used. Implementation: hash map + doubly linked list; every operation is O(1).
- **LFU:** evict the least frequently used. Implementation: frequency buckets (O(1)) or a heap (O(log n)). Weakness: old popular items linger.
- **CLOCK:** cheap approximation of LRU using a "recently used" bit and a moving pointer.
- **SIEVE:** a FIFO queue with a "visited" bit and a roaming "hand". Very simple and very strong.
- **S3-FIFO:** three FIFO queues: a small one (about 10% of cache) that filters items used only once, a main one, and a ghost queue (keys only, no data) that remembers recently evicted items. Items hit again while in the small queue get promoted to main.
- **W-TinyLFU:** a small window cache plus a main cache; a compact frequency sketch (count-min sketch) decides whether a newcomer deserves to replace the victim.
- **Belady's OPT:** the theoretical best. Evicts the item whose next use is furthest in the future. Needs the future, so it is only possible offline. We use it as the upper bound line in graphs.
- **One-hit wonder:** an object requested once and never again. Real workloads have many. Good policies avoid letting them push out useful items.
- **Ghost queue:** metadata-only record of evicted keys. Lets a policy notice "we evicted that too early".

## 2.3 Workload concepts
- **Trace:** a file of requests (timestamp, key, size, operation...). **Trace replay** = feeding a trace into a policy to measure it. Identical trace for every policy = fair comparison.
- **Zipf distribution:** a few items get most requests ("popular items"), a long tail gets few. Parameter alpha controls skew (higher = more skewed). Real web and KV traffic is roughly Zipf-like.
- **Scan:** a one-time sequential read of many items that pollutes caches.
- **Phase change / popularity shift:** the popular set changes (a story goes viral).
- **Session:** the sequence of requests from one user or client. Needed to learn "what follows what".
- **Reuse distance:** number of other distinct items requested between two requests to the same item. Small reuse distance = likely hit.

## 2.4 Latency and load testing concepts
- **Percentiles:** p50 = typical; p99 = the slowest 1%. Tail latency (p99, p99.9) is what users feel and what interviewers ask about.
- **Throughput:** requests per second.
- **Closed-loop vs open-loop load:** closed-loop clients wait for each reply before sending the next, which hides slowdowns. Open-loop sends at a fixed rate regardless. Use open-loop for latency claims.
- **Coordinated omission:** a measurement bug where slow responses make the tester send fewer requests, hiding the slowness. Avoid it with open-loop load generation.
- **HdrHistogram:** a library that records latencies accurately across a huge range; use it instead of averaging.
- **Cache stampede (thundering herd):** many requests miss the same key at once and all hit the database. Solved with **singleflight** (only one fetch per key; others wait for its result).

## 2.5 Concurrency concepts (Go)
- **Goroutine:** lightweight thread. **Channel:** typed pipe between goroutines. **Mutex:** lock protecting shared data.
- **Race condition:** two goroutines touching the same data unsafely. Detect with `go test -race`.
- **Sharding inside a node:** split the map into N shards (for example 64), each with its own lock, so requests for different keys rarely wait for each other.
- **Lock contention:** many goroutines waiting for the same lock; the main cause of throughput collapse.

## 2.6 Distributed systems concepts
- **Consistent hashing:** keys and nodes are placed on a ring by hash; a key belongs to the next node clockwise. Adding/removing a node moves only a small share of keys. **Virtual nodes** (for example 100-200 points per node) even out the load.
- **Replication:** copies of data on other nodes. For a cache it protects availability and avoids a backend stampede after node loss.
- **Heartbeat / failure detection:** nodes (or the router) ping regularly; no reply within a timeout = presumed dead. Trade-off: short timeout = fast detection but false alarms.
- **Consensus (Raft):** protocol for nodes to agree on shared state. We do NOT implement it.
- **Hot key:** one key so popular that its node is overloaded despite balanced hashing.
- **CAP intuition:** during network failure a system chooses consistency or availability; caches generally choose availability.

## 2.7 Machine learning concepts
- **Feature:** an input number the model sees (for example "accesses in the last minute").
- **Label:** the answer we train toward (for example "was this object requested again within H requests").
- **Train / validation / test split:** for time-ordered data, split **by time** (train on the past, test on the future). Never shuffle randomly: that leaks the future into training.
- **Data leakage:** accidentally using information that would not exist at prediction time. The most common beginner error.
- **Logistic regression:** weighted sum of features turned into a probability. Tiny, fast, explainable.
- **Gradient-boosted trees (LightGBM/XGBoost):** many small decision trees added together. Handles messy features well. Inference is a few hundred comparisons.
- **Precision / recall:** of the things predicted, how many were right / of the things that happened, how many were predicted.
- **Calibration:** whether "0.8 probability" really means about 80% of the time. Matters because the value score multiplies probabilities.
- **Objective mismatch:** a model with lower prediction error can still give a worse cache. Always judge by miss ratio, not just model accuracy.
- **Markov model (order 1):** counts how often B follows A; P(B|A) = count(A->B) / count(A). Our first prefetch model.
- **Concept drift:** the traffic changes so a trained model goes stale.

## 2.8 Prefetching concepts
- **Prefetch:** load an item before it is requested.
- **Useful prefetch:** requested before it is evicted or expires. **Wasted prefetch:** never used. **Late prefetch:** requested while still being fetched (saves only part of the wait).
- **Accuracy** = useful prefetches / total prefetches. **Coverage** = misses avoided by prefetch / misses without prefetch. **Timeliness:** how far ahead of the request it arrived.
- **Cache pollution:** useless prefetched items pushing out useful ones.

## 2.9 Glossary quick list
Hit ratio, byte hit ratio (hits weighted by size), miss penalty, AMAT (average access time), p50/p95/p99, throughput, working set, ghost queue, sampled eviction, shadow simulation, singleflight, ablation (turn one component off to see its effect), baseline, paired comparison, threat to validity.

---

# PART 3. ARCHITECTURE, REPOSITORY AND INTERFACES

## 3.1 Big picture
```
              +------------------- Research track (Python/Go simulator) -------------------+
              | traces/synthetic -> simulator -> policies (LRU..S3-FIFO..Learned..Unified) |
              |                      -> miss-ratio graphs, OPT gap, model training data    |
              +------------------------------------------------------------------------------+
                                      | same policy logic, same traces, cross-checked
              +------------------- System track (Go) --------------------------------------+
Client/Load  ->  Router  ->  Cache Node 1..N  ->  Backend DB (with injected latency)
generator        (consistent   [store | policy | telemetry | prefetch | guard | replica]
                  hashing)             |
                                       +--> telemetry log --> Python (offline training) --> model file --> node
```
The cache must work with **no model at all**. The model is a plug-in policy layer that can be removed at any time.

## 3.2 Repository layout (create exactly this)
```
adaptive-cache/
  README.md                    # what, why, how to run, results summary
  docs/                        # design notes, decision log, experiment log, paper drafts
  sim/                         # research simulator (Python)
    policies/                  # lru.py lfu.py fifo.py clock.py sieve.py s3fifo.py tinylfu.py opt.py learned.py unified.py
    workloads/                 # generators + trace loaders
    runner.py                  # run (trace x policy x cache size) -> CSV
    analysis/                  # notebooks/scripts for graphs and stats
  ml/                          # training code
    features.py labels.py train.py export.py evaluate.py
  cache/                       # Go module
    cmd/node/                  # cache node server
    cmd/router/                # router
    cmd/loadgen/               # load generator and trace replayer
    cmd/backend/               # fake slow database server
    internal/store/            # sharded map, TTL
    internal/policy/           # Policy interface + lru lfu fifo sieve s3fifo tinylfu learned unified
    internal/telemetry/        # non-blocking event logger
    internal/prefetch/         # transition model, queue, workers, budget controller
    internal/guard/            # shadow simulation + fallback controller
    internal/cluster/          # ring, membership, replication
    internal/model/            # loaders for exported models
  deploy/                      # docker-compose.yml, netem scripts, grafana dashboards
  data/                        # traces (gitignored; download scripts instead)
  results/                     # CSVs, figures, with the exact commands used (versioned)
  scripts/                     # run_all_experiments.sh, make_figures.sh
```

## 3.3 Core interfaces (keep these stable so every policy is swappable)

**Go: eviction policy**
```go
type Policy interface {
    OnHit(key string, now time.Time)
    OnInsert(key string, size int64, cost time.Duration, now time.Time)
    Victim() (key string, ok bool)      // who should leave next
    OnEvict(key string)
    OnDelete(key string)
    Name() string
}
// Optional capability, implemented by policies that can score items:
type Scorer interface { Score(key string, now time.Time) float64 }
```
**Python simulator policy:** same method names (`on_hit`, `on_insert`, `victim`, `on_evict`) so logic can be compared line by line.

**Prefetcher interface**
```go
type Predictor interface {
    Observe(sessionID, key string)                        // learn from each request
    Predict(sessionID, key string) []Candidate            // top-k likely next keys
}
type Candidate struct{ Key string; Prob float64 }
```

## 3.4 Data formats

**Trace CSV (one request per line):** `timestamp_ms,session_id,key,op,size_bytes,miss_cost_ms`
(`op` in GET/SET/DELETE. Where a real trace lacks session or cost, fill with documented defaults and say so.)

**Telemetry event (written by nodes, non-blocking):** `ts_ms,node_id,session_id,key,op,hit(0/1),latency_us,size,policy_name,prefetched(0/1)`

**Results CSV:** `experiment_id,workload,policy,cache_size_frac,seed,hit_ratio,byte_hit_ratio,p50,p95,p99,throughput,cpu_pct,mem_mb,prefetch_accuracy,wasted_bytes,notes`

**Model file:** JSON with `type`, `feature_names` (in order), `scaler` (if any), weights or trees, `version`, `trained_on` (trace names and time range), `metrics`. The Go loader must refuse a file whose feature list does not match.

## 3.5 Tooling decisions
- Go 1.22+, Python 3.11+, git, Docker + docker-compose, `pprof` (Go profiling), `go test -race`, pandas, numpy, scikit-learn, LightGBM, matplotlib.
- Reference tools for validation: **libCacheSim** (an established cache simulator with many policies and traces; use it to cross-check your simulator's numbers). Optional reference caches for sanity benchmarking: Redis/Memcached, Ristretto (Go W-TinyLFU).
- Observability: Prometheus + Grafana only if time allows. `/metrics` endpoint is cheap and worth building early.


---

# PART 4. THE PHASES

Every phase has: **Goal, Why it exists, Learn first, Build (tasks), Deliverables, Exit criteria, Outcome, Defend it, Pitfalls.**
Tasks are checkboxes. Do them in order.

---

## PHASE 0. Environment and fundamentals

**Goal:** a working toolchain, a repo, and just enough Go and Python to start.

**Why:** most beginners lose weeks to setup and basic mistakes. A clean base saves the whole project.

**Learn first (in this order, only what is needed):**
- Go: variables, structs, slices, maps, interfaces, error handling, goroutines, channels, `sync.Mutex`, `sync.RWMutex`, `testing` package, modules.
- Python: pandas basics, matplotlib, functions/classes, virtual environments.
- Git: commit, branch, tag. Docker: image, container, compose file.

**Build:**
- [ ] Install Go, Python, Git, Docker. Verify with `go version`, `python --version`, `docker run hello-world`.
- [ ] Create the repo with the layout from 3.2 (empty folders with README stubs).
- [ ] Write a tiny Go program: an HTTP server with `/ping` returning "pong", plus a Go test for it.
- [ ] Write a tiny Python script that reads a CSV with pandas and plots a line chart.
- [ ] Start `docs/experiment-log.md` (every experiment gets: date, question, command, result, conclusion).
- [ ] Start `docs/decision-log.md` seeded with Part 1D.

**Deliverables:** repo skeleton, hello-world Go server with a passing test, hello-world plot, two logs created.

**Exit criteria:** `go test ./...` passes; `python` plot script runs; repo is committed and tagged `phase-0`.

**Outcome:** you can build, test and run Go and Python on your machine.

**Defend it:** why two languages? (Go for the concurrent system, Python for data and ML; each used where it is strongest.)

**Pitfalls:** installing everything at once without testing; no logs from day one.

---

## PHASE 1. Literature review and experiment protocol

**Goal:** know the field and write the rules of your experiments *before* running them.

**Why:** a pre-written protocol stops you from tuning the test to flatter your idea. It is also half of your paper's related-work section.

**Learn first:** how to read a systems paper (abstract -> intro -> design -> evaluation -> limitations), the terms in Part 2.

**Build:**
- [ ] Read fully (not just abstracts): S3-FIFO, SIEVE, LRB, HALP, GL-Cache, 3L-Cache, the OSDI 2026 learning-augmented heuristics paper, Catcher+, LHD. Skim: ARC, LeCaR, CACHEUS, TinyLFU, SHARDS, GDSF.
- [ ] Build a **literature matrix** (spreadsheet): paper | venue/year | problem | method | workloads | baselines | metrics | overhead reported? | robustness reported? | limitations | what we reuse | gap.
- [ ] Verify the unverified items in 1.9. Remove anything you cannot verify.
- [ ] Write `docs/protocol.md` containing: research question and hypotheses (Part 1), the baseline list, workload list, metrics (Appendix C), cache sizes, number of runs, statistics to use, what counts as "learning helps", what counts as a failure, and the rule that results get reported either way.
- [ ] Write a one-page **related work draft** grouped by theme: heuristics, learned eviction, cache-level learning, prefetching, distributed caching.

**Deliverables:** literature matrix, verified reference list, `protocol.md`, related-work draft.

**Exit criteria:** you can explain in 2 minutes, without notes, how your project differs from S3-FIFO, LRB, HALP and S4-FIFO, and which hypotheses could be disproved.

**Outcome:** an honest, defensible research position and a fixed protocol.

**Defend it:** "Why isn't this just LRB or HALP?" (Different scope: open distributed software cache, joint eviction + prefetch decision, safety guard, measured overhead; and we make no claim of being first.)

**Pitfalls:** citing papers you have not opened; changing the protocol after seeing results (if you must, log it as a deviation).

---

## PHASE 2. Workloads and traces

**Goal:** a library of repeatable request streams: synthetic ones you control and real ones you can cite.

**Why:** all conclusions depend on workloads. Synthetic shows *why* a policy works; real traces show *whether* it works.

**Learn first:** Zipf distribution, sessions, reuse distance, how traces are formatted.

**Build:**
- [ ] **Synthetic generators** (Python, seeded for reproducibility) writing the trace CSV from 3.4:
  1. Zipf (alpha in 0.6, 0.8, 1.0, 1.2).
  2. Uniform random (control: learning should not win).
  3. Loop/cyclic (a scan slightly larger than the cache; LRU's worst case).
  4. Scan-polluted (hot set + long one-time scans).
  5. Popularity shift (hot set changes every N requests).
  6. Viral burst (sudden hot key).
  7. **Session-dependent** (a user opens `product_X`, then `product_X_reviews` with probability p1, then `product_X_recs` with p2; many products; noise requests interleaved from other sessions).
  8. **Variable size and variable miss cost** (object sizes from a heavy-tailed distribution such as log-normal; costs vary per object class). Required for Phase 11, otherwise the value score reduces to plain probability.
- [ ] **Real traces:** download scripts (not the data in git) for several public sets. Candidates: cache traces released with the Twitter OSDI 2020 study, Meta CDN/KV traces, Wikimedia CDN, Tencent and Alibaba block traces, MSR Cambridge, FIU. Find them via the libCacheSim documentation (libcachesim.com) and the SNIA IOTTA trace repository; check each license/terms.
- [ ] A **trace loader** converting each real trace to the common CSV. Document defaults for missing fields (session id, size, cost).
- [ ] A **trace statistics script:** number of requests, unique keys, one-hit-wonder fraction, estimated Zipf alpha, size distribution, reuse-distance histogram.
- [ ] For prefetch testing on real data, look for traces with sequential or session structure (block traces have sequential access; click-stream datasets can be mapped to key sequences). Verify availability and licenses first.

**Deliverables:** `sim/workloads/` with 8 generators, loaders for at least 3 real traces, stats report per workload.

**Exit criteria:** regenerating a workload with the same seed gives a byte-identical file; the stats script confirms the intended property (for example the Zipf workload shows a fitted alpha close to the target).

**Outcome:** a workload zoo with known properties.

**Defend it:** "Why synthetic and real?" (Synthetic isolates one property at a time; real checks nothing important was missed.) "Why a variable-size workload?" (Otherwise the size term in the value score is constant.)

**Pitfalls:** one workload only; unseeded randomness; assuming sizes/costs exist in real traces when they do not.

---

## PHASE 3. Trace-driven simulator, classic policies and Belady OPT

**Goal:** a fast, correct simulator that replays a trace through any policy and reports miss ratios.

**Why:** thousands of experiments in minutes; and the correctness foundation for everything after.

**Learn first:** LRU/LFU/FIFO/CLOCK implementation, Belady OPT, what miss ratio curve means.

**Build:**
- [ ] `runner.py`: `run(trace, policy, cache_size) -> metrics`. Cache size can be an object count and, optionally, bytes. Report hit ratio and byte hit ratio. Exclude a configurable warm-up fraction.
- [ ] Policies: FIFO, LRU, LFU (O(1) buckets), CLOCK.
- [ ] **Belady OPT:** precompute, for each request, the index of that key's next request (one backward pass); evict the cached key whose next request is furthest away. Use as the upper bound.
- [ ] **Miss ratio curve:** run each policy at cache sizes 0.1%, 1%, 5%, 10%, 20%, 40% of the number of unique objects in the trace.
- [ ] **Unit tests** with hand-made tiny traces whose answers you compute by hand (for example the A,B,A,C,A example with capacity 2 under LRU and OPT).
- [ ] **Cross-check against libCacheSim:** pick 3 traces and 3 cache sizes; your LRU/FIFO/OPT miss ratios must match libCacheSim's within a tiny rounding difference. Log any mismatch and fix it.
- [ ] First graphs: miss ratio vs cache size per workload, one line per policy plus OPT.

**Deliverables:** simulator, 4 classic policies + OPT, tests, validation note, first graphs.

**Exit criteria:** all hand-checked tests pass; match with libCacheSim on the validation set; OPT is never worse than any other policy on any run (if it is, there is a bug).

**Outcome:** a trusted measuring instrument, and the first view of how much room exists between LRU and the theoretical best.

**Defend it:** "How do you know your simulator is right?" (Hand-computed tests, OPT sanity property, cross-validation against libCacheSim.)

**Pitfalls:** counting warm-up misses; off-by-one in cache capacity; OPT that sorts by wrong direction; comparing at one cache size only.

---

## PHASE 4. Modern baselines and the headroom gate

**Goal:** implement the strong modern heuristics and measure how much room is left for learning.

**Why:** if SIEVE or S3-FIFO is already close to OPT on a workload, there is little for any learned policy to gain there. This phase tells you where to focus.

**Learn first:** S3-FIFO, SIEVE, TinyLFU papers (re-read the algorithm boxes).

**Build:**
- [ ] SIEVE (queue + visited bit + hand).
- [ ] S3-FIFO (small ~10%, main, ghost; small frequency counter; promotion rules as in the paper).
- [ ] W-TinyLFU (window + main + count-min sketch + doorkeeper; or a simplified faithful version, documented).
- [ ] Optionally ARC and LeCaR for completeness.
- [ ] Validate each against libCacheSim on the same traces.
- [ ] **Headroom analysis:** for every workload and cache size compute `gap = (miss_ratio_best_heuristic - miss_ratio_OPT)`. Produce a heat map (workload x cache size).
- [ ] **Decision gate (write the conclusion in the experiment log):**
  - Large gap on workloads with patterns -> learned eviction has room; proceed as planned.
  - Small gap everywhere -> shift emphasis to prefetching, cost/size awareness and the distributed system; learned eviction becomes a measured "does not help" result.

**Deliverables:** 3+ modern baselines validated, headroom heat map, gate decision.

**Exit criteria:** miss ratios agree with libCacheSim; the gate decision is written down with the evidence.

**Outcome:** you know where learning could possibly matter, before building any model.

**Defend it:** "Why compare against S3-FIFO and SIEVE?" (Recent top-venue work shows simple heuristics are very strong and widely deployed; beating only LRU/LFU is not meaningful.)

**Pitfalls:** half-implemented S3-FIFO that differs from the paper; skipping validation.

---

## PHASE 5. Go single-node cache engine

**Goal:** a correct, concurrent, in-process cache library in Go with pluggable policies.

**Why:** this is the heart of the system project and the strongest SDE interview material.

**Learn first:** Go interfaces, `container/list`, sharded locks, TTL strategies, `go test -race`, benchmarks (`testing.B`).

**Build:**
- [ ] `store`: sharded map (for example 64 shards by key hash), each shard with its own RWMutex. Operations: Get, Set (with optional TTL), Delete. Track item size.
- [ ] Capacity in bytes and/or items. When full, ask the policy for a victim.
- [ ] TTL: lazy expiry on access + a background sweeper goroutine that samples keys.
- [ ] Policies implementing the `Policy` interface: FIFO, LRU, LFU, SIEVE, S3-FIFO (ported from your Phase 3-4 logic). Policy state is per shard, or use one global policy with a lock; start per-shard and document the effect on hit ratio.
- [ ] **Sampled eviction support:** keep a slice of keys with an index map (swap-delete) so you can pick K random candidates in O(K). Needed in Phases 8 and 11.
- [ ] **Golden test:** replay the same trace through the Go cache (single shard, no TTL) and through the Python simulator; miss ratios must match exactly for FIFO/LRU/LFU and match closely for SIEVE/S3-FIFO. This is your cross-validation between tracks.
- [ ] `go test -race` clean; unit tests for every operation, expiry, eviction order, concurrent access.
- [ ] Micro-benchmarks: ops/sec for Get/Set under 1, 8, 64 goroutines; profile with pprof; find and remove the top lock-contention hotspot; record before/after.

**Deliverables:** `internal/store`, `internal/policy` with 5 policies, tests, golden test, benchmark results.

**Exit criteria:** race detector clean; golden test passes; throughput scales with goroutines (not collapsing) and the bottleneck analysis is written.

**Outcome:** a real concurrent cache that behaves identically to your simulator.

**Defend it:** "Why shard?" (A single lock serializes everything; sharding lets non-conflicting requests proceed together.) "Why per-shard policies?" (Less contention; cost: slightly different global behaviour; measured in an ablation.)

**Pitfalls:** holding a lock while calling the backend; forgetting to update policy metadata on hit; TTL scans that block shards; unbounded memory from the ghost queue.

---

## PHASE 6. Server layer, fake backend and benchmark harness

**Goal:** wrap the cache in a network server, add a slow "database", and build a load generator that measures latency honestly.

**Why:** latency and throughput claims need a real request path. Also this is where the miss penalty becomes real.

**Learn first:** HTTP vs raw TCP (use HTTP/JSON or a simple binary protocol; HTTP is easier to debug), open-loop load generation, coordinated omission, HdrHistogram, singleflight.

**Build:**
- [ ] `cmd/node`: server exposing GET/SET/DELETE and `/metrics` (hit ratio, evictions, memory, request counts).
- [ ] `cmd/backend`: fake database. Returns a value for any key after an injected delay (configurable, per-key-class so costs vary; for example 5, 20, 100 ms) with jitter. Optionally later replace with PostgreSQL to show realism.
- [ ] Miss path: node -> backend, using **singleflight** so concurrent misses on one key cause one backend call.
- [ ] `cmd/loadgen`: (a) **trace replayer** that preserves arrival timing or a target rate, (b) **open-loop** mode at a fixed request rate, (c) closed-loop mode for max-throughput tests, (d) records every latency in an HdrHistogram, (e) outputs the Results CSV schema.
- [ ] Measurement discipline: warm-up period excluded, fixed duration, fixed seed, record CPU/memory of node (via `/metrics` or docker stats).
- [ ] Baseline experiments: LRU vs LFU vs SIEVE vs S3-FIFO on three workloads, through the full server path; compare hit ratios with the simulator's (they should agree closely), and report p50/p95/p99.
- [ ] Optional sanity reference: run Redis with `maxmemory-policy allkeys-lru` on one workload to show where your engine stands. Do not claim to beat it.

**Deliverables:** node, backend, loadgen, first end-to-end results, singleflight stampede test.

**Exit criteria:** simulator and server hit ratios agree within a small tolerance on the same trace; a stampede test shows backend calls collapse from N to 1 per key with singleflight; repeating a run gives similar numbers.

**Outcome:** a measuring rig for latency and throughput, plus first real-system numbers.

**Defend it:** "Why open-loop?" (Closed-loop hides queueing delays and understates tail latency.) "Why singleflight?" (Prevents stampede on the backend during popular-key misses.)

**Pitfalls:** measuring with the load generator and cache fighting over the same CPU cores without noting it; reporting averages instead of percentiles; forgetting warm-up.

---

## PHASE 7. Telemetry and dataset pipeline

**Goal:** turn request traffic into clean, leak-free training data.

**Why:** the model is only as good as its data; most ML failures here are data bugs, not model bugs.

**Learn first:** feature engineering, label design, time-based splitting, data leakage.

**Build:**
- [ ] `internal/telemetry`: non-blocking event logger (buffered channel + writer goroutine; if the buffer is full, **drop the event and count drops**, never block a request).
- [ ] Offline path first: generate training data directly from traces in Python (fast, thousands of runs). Online telemetry from the Go system is for the end-to-end demo and for checking that online and offline features agree.
- [ ] **Per-key features (computed using only the past):** time since last access; access count in last 1/5/15 windows (use request-count windows in the simulator, time windows in the system); last 1-3 inter-arrival gaps and their mean; object size; object age; recent miss cost; whether last access was a prefetch. Keep the list short and document each feature.
- [ ] **Label design (choose and document; try more than one):**
  - L1: "will this key be requested again within H future requests?" with H set relative to cache capacity (for example the number of requests in which about as many distinct keys appear as the cache holds).
  - L2 (Belady-style, as in LRB): "is the key's next use beyond the boundary at which OPT would have evicted it?"
  - L3 (regression): log of time/distance to next request.
- [ ] **Time-based split:** train on the first part of each trace, validate on the next, test on the last. Write a test that fails if any training row's timestamp is later than any test row's.
- [ ] **Leakage audit:** list each feature and state in one sentence why it would be available at decision time.
- [ ] Dataset versioning: save feature-spec + trace names + seeds + split points with each dataset.

**Deliverables:** feature/label code, datasets, leakage tests, telemetry logger.

**Exit criteria:** the time-split test passes; online vs offline feature values match on a replayed trace (within rounding); the logger drops (not blocks) under overload, and the drop counter works.

**Outcome:** a trustworthy dataset and a safe telemetry path.

**Defend it:** "How do you avoid leakage?" (Time-ordered splits, features from the past only, an automated test.) "Why not block when the log is full?" (Telemetry must never hurt request latency.)

**Pitfalls:** random train/test splits; labels computed with the whole trace and then accidentally used as features; telemetry slowing the hot path.

---

## PHASE 8. Learned eviction (simulator first, then Go)

**Goal:** train models that score items for eviction, evaluate by **miss ratio** (not just model accuracy), then deploy the best one in Go.

**Why:** this tests H1 and H4.

**Learn first:** logistic regression, gradient-boosted trees, calibration, feature importance, objective mismatch (Part 2.7), why OSDI 2026 argues per-miss object-level learning is fragile.

**Build:**
- [ ] **Model ladder:** (1) logistic regression, (2) LightGBM small (for example 20-50 trees, shallow). Optional offline-only comparison: a small sequence model, to answer "is more complexity worth it" without ever putting it in the hot path.
- [ ] Train per label design (L1, L2). Report AUC and calibration for information, but the **decision metric is miss ratio**.
- [ ] **Learned policy in the simulator:** on eviction, sample K candidates (try K = 8, 16, 32, 64), score each, evict the lowest "reuse probability". Compare against all baselines on all workloads and cache sizes. Use the headroom heat map: did learning close any of the gap, and where?
- [ ] **Cache-level alternative (inspired by the OSDI 2026 idea):** a small model that chooses among a few parameter settings of a heuristic (for example S3-FIFO's small-queue size) based on cache-level statistics, applied periodically. Implement as a comparison arm; it may beat per-object scoring.
- [ ] **Cost measurement:** time per scoring decision, per eviction (K candidates), memory of model and features, throughput impact in a micro-benchmark.
- [ ] **Export:** logistic weights or tree dump to the model JSON file; Go loader that evaluates it with plain code. Write a test: the Go prediction equals the Python prediction on 10,000 sample rows (within floating-point tolerance).
- [ ] `internal/policy/learned`: implements `Policy` and `Scorer`; sampled eviction; model loaded at start; no Python at runtime.
- [ ] Run the Go system with learned eviction on the same workloads as Phase 6; compare simulator vs system miss ratios.

**Deliverables:** trained models, learned policy in simulator and in Go, cost table, comparison graphs, a written answer to H1 and H4.

**Exit criteria:** Go-vs-Python prediction equality test passes; learned policy results reproduce between simulator and system; cost table filled in; conclusions state clearly on which workloads learning helped, did nothing, or hurt.

**Outcome:** evidence-based answer to "does learned eviction help, where, and at what cost".

**Defend it:** "Why not LSTM?" (Inference cost and fragility on the critical path; offline comparison shows what it would buy.) "Why evaluate by miss ratio?" (Lower prediction error does not guarantee fewer misses.) "What if it loses to S3-FIFO?" (That is a reportable result; the guard in Phase 9 and the prefetch/value-score work still contribute.)

**Pitfalls:** judging success by model accuracy; testing on the training trace; ignoring K; reporting only the traces where learning wins.

---

## PHASE 9. Safety guard and fallback

**Goal:** guarantee the learned policy can never make the cache much worse than a safe baseline, and that model failure never stops the cache.

**Why:** tests H5. Recent work shows learned caches can perform worse than plain FIFO on some traces; a guard directly addresses the biggest practical objection to learned caching.

**Learn first:** shadow simulation, spatial sampling of keys (the idea in SHARDS), hysteresis (not flipping back and forth).

**Build:**
- [ ] **Failure fallback:** model inference has a time budget (for example 100 microseconds per scoring call, enforced by design: scoring is pure compute with no I/O). If the model file is missing, invalid, or a panic is recovered, switch to the baseline (LRU or S3-FIFO) and log the reason.
- [ ] **Shadow simulation:** run a small, scaled-down copy of the baseline policy on a **sample of keys** (include a key if hash(key) mod 100 < R, for example R = 5 or 10, with shadow capacity scaled by the same fraction). It sees only metadata (keys and sizes), no values. It estimates "what miss ratio would the baseline have achieved".
- [ ] **Guard controller:** every window (for example 50,000 requests), compare live miss ratio on sampled keys vs the shadow baseline's. If live is worse by more than a margin for N consecutive windows, switch the live policy to the baseline; switch back only after the learned policy shows consistent improvement in shadow-vs-shadow comparison (hysteresis).
- [ ] **Fault injection tests:** corrupt the model file; make inference artificially slow; feed a workload on which the model was never trained (drift); kill and restart. In each case record hit ratio over time and show it stays near baseline.
- [ ] **Overhead of the guard itself:** CPU and memory with R = 1%, 5%, 10%.
- [ ] **Worst-case metric:** miss ratio increase over FIFO (or the baseline) on the worst trace, with and without the guard.

**Deliverables:** guard package, fault-injection test suite, overhead table, worst-case comparison.

**Exit criteria:** under each injected fault, the cache stays correct and its hit ratio stays within the margin of the baseline; with the guard, worst-case degradation is smaller than without.

**Outcome:** the "ML must not become a single point of failure" claim is demonstrated, not just stated.

**Defend it:** "Why shadow on sampled keys?" (Cheap estimate of a baseline's result on live traffic with tiny memory.) "Why hysteresis?" (Avoids flip-flopping on noisy windows.) "Why not just stop using ML?" (Some workloads do benefit; the guard keeps the benefit and removes the risk.)

**Pitfalls:** shadow cache sized incorrectly; windows so short that noise triggers switches; guard code on the hot path doing heavy work.

---

## PHASE 10. Predictive prefetching

**Goal:** learn "what usually comes next" and load it early, in the background, without hurting normal requests.

**Why:** tests H2. Prefetching is a benefit LRU/LFU cannot provide at all, but it can also waste resources, so it must be measured carefully.

**Learn first:** Markov chains, prefetch accuracy/coverage/timeliness (Part 2.8), bounded queues and worker pools in Go.

**Build:**
- [ ] **Predictor v1: first-order Markov per session.** On each request in a session, update count(prev -> current). Predict top-k successors with confidence = count(prev->next)/count(prev). Memory bounded: keep at most M successors per key, decay old counts, cap table size (evict least useful entries).
- [ ] **Use the session id.** Never build transitions from the global interleaved stream.
- [ ] **Simulator first:** implement prefetch in the simulator with a modeled fetch latency; run on workload 7 (session-dependent) and on real sequential traces. Metrics: accuracy, coverage, timeliness, wasted bytes, effect on miss ratio.
- [ ] **Go prefetch engine:** bounded queue -> worker pool -> backend fetch -> insert. Rules: dedupe (skip if cached or already in flight), drop when the queue is full, respect a backend-load budget, never block the request path.
- [ ] **Basic controls:** minimum confidence, maximum prefetches per request, maximum fraction of cache that prefetched-but-unused items may occupy.
- [ ] **Self-adjusting limit (friend's #7):** every 100 prefetches compute accuracy; if wasted fraction exceeds a high threshold, lower aggressiveness (raise min confidence or cut the per-request cap); if accuracy is high, raise it. Compare fixed vs adaptive limit.
- [ ] **Optional upgrade:** second-order Markov or a small tree model for P(next | recent two keys); compare accuracy gain vs cost.
- [ ] **Experiments:** prefetch off vs on, on (a) workload 7 where it should help, (b) random and Zipf workloads where it should not, (c) real traces. Report the hit-ratio gain, p99 change, backend traffic increase and wasted bytes.
- [ ] **Two prefetch insertion modes for later:** insert prefetched items at the normal position vs into a probationary area (needed in Phase 11).

**Deliverables:** predictor, prefetch engine (sim and Go), adaptive limit, experiment results with the honest positive and negative cases.

**Exit criteria:** on workload 7 prefetching raises hit ratio and cuts p99; on random workloads the controls keep waste small; queue never grows without bound under overload; request latency is unaffected by prefetch activity (verify with a load test).

**Outcome:** a measured answer to H2.

**Defend it:** "How do you avoid wasting bandwidth?" (Confidence threshold, per-request cap, queue limits, adaptive control, and measured waste.) "Why per-session?" (Interleaving of clients would otherwise destroy the order information.)

**Pitfalls:** prefetching on global order; unbounded transition table; counting a prefetch as useful when it arrived after the request; prefetch burst overloading the backend.

---

## PHASE 11. Unified value score, prefetch-aware admission and mode switch (main contribution)

**Goal:** make eviction and prefetch admission use **one score**, and test it honestly against separate rules.

**Why:** tests H3. It addresses a real problem: independent rules let prefetching push out something more useful.

**Learn first:** LHD (hit density), GDSF (cost-size-frequency), expected value reasoning. Note: probability x cost / size is related to these; cite them.

**Definitions (write these in `docs/design-value-score.md`):**
- `V(k) = P_reuse(k) x C_miss(k) / S(k)`
  - `P_reuse(k)`: calibrated probability that key k is requested again soon (from the Phase 8 model).
  - `C_miss(k)`: expected time saved by having k cached: measured backend fetch time for k (running average per key or class).
  - `S(k)`: size in bytes.
- For a **prefetch candidate c**: `V(c) = P_next(c) x C_miss(c) / S(c)`, where `P_next(c)` is the predictor's probability that c is requested within a lookahead window. **Note it is a different probability from `P_reuse`.** Define the window and keep it consistent.
- **Admission rule:** prefetch c only if `V(c) > margin x min V(victims)` where victims are K sampled items. Otherwise skip.

**Build:**
- [ ] **Mode A (separate rules):** learned eviction by `P_reuse` only; prefetch by confidence threshold. (Phases 8 and 10 as they are.)
- [ ] **Mode B (unified):** eviction by lowest V; prefetch admission by the rule above.
- [ ] **Mode B' (prefetch-aware admission):** prefetched items enter a small probationary region (in the spirit of S3-FIFO's small queue) and are promoted only on a real hit; wrong prefetches leave quickly without displacing main items. Test with and without the unified score.
- [ ] Calibration: check that `P_reuse` and `P_next` are calibrated (reliability plot); apply calibration (for example isotonic or Platt) if not. Without calibration the product is meaningless.
- [ ] **Experiments:** modes A, B, B' and the baselines on: session-dependent workload, variable size/cost workload, combined variable size/cost + session workload, and real traces. Sweep cache size and margin. Metrics: hit ratio, byte hit ratio, total time saved (AMAT), wasted prefetches, p99, CPU.
- [ ] **Ablation of V's three terms:** probability only; probability x cost; probability / size; full V. Show which term earns its keep.
- [ ] **Auto-switch (friend's #9, optional):** use the Phase 9 shadow machinery to run both modes on sampled keys; switch to the one that is doing better over recent windows; measure recovery speed after workload changes and extra CPU.
- [ ] **Be ready to report:** "On uniform-size, uniform-cost workloads B equals A (no difference), because S and C are constants." This is expected and is evidence of understanding, not failure.

**Deliverables:** modes A/B/B', calibration code, ablation study, mode-comparison graphs, auto-switch (optional).

**Exit criteria:** the three modes run on the same traces and cache sizes; all results saved; a plain-language conclusion states when each mode wins; the ablation shows the contribution of each term.

**Outcome:** the project's core research result (positive, mixed, or negative, all valid).

**Defend it:** "Isn't this just GDSF/LHD?" (Related, cited; our contribution is using one score for both eviction and prefetch admission in a distributed software cache and testing it against separate rules.) "When does it not help?" (Uniform size/cost, or random traffic.) "Why calibrate?" (Products of probabilities need honest probabilities.)

**Pitfalls:** treating `P_reuse` and `P_next` as the same thing; scoring all items on every eviction (use sampling); unstated margins and windows; claiming victory without the ablation.

---

## PHASE 12. Distributed layer: sharding, routing, membership

**Goal:** run N cache nodes behind a router that places keys with consistent hashing.

**Why:** gives the project its distributed-systems substance and tests behaviour that single-node results cannot show.

**Learn first:** consistent hashing with virtual nodes, stateless routers, heartbeats, Docker networking, `tc netem` (inject network delay).

**Build:**
- [ ] `internal/cluster/ring`: hash ring (a sorted slice of virtual-node hashes plus binary search). Use a fast non-cryptographic hash. Parameters: virtual nodes per node (try 50, 100, 200).
- [ ] **Unit tests on the ring:** distribution evenness (measure max/mean load across nodes for 100k keys); adding one node moves about 1/(N+1) of keys, not all.
- [ ] `cmd/router`: stateless HTTP proxy: hash key -> node -> forward -> return. Timeouts and one retry on a different replica if available (Phase 13).
- [ ] **Membership:** static node list in config + periodic health checks by the router (heartbeat). Mark nodes up/down with a failure-detection threshold. Optionally use a library such as hashicorp/memberlist instead of writing gossip yourself. **Do not implement Raft.**
- [ ] `deploy/docker-compose.yml`: backend + 3 nodes + router + loadgen, with per-container CPU/memory limits to make runs repeatable.
- [ ] **Network realism:** use `tc netem` in containers to add, for example, 1-5 ms latency between router and nodes; document it.
- [ ] **Per-node policy state:** each node learns and decides locally (own telemetry, same shared model file). Document what this implies for a hot node.
- [ ] **Experiments:** 1 vs 2 vs 3 vs 5 nodes (throughput, latency, hit ratio); hot-key skew workload (what happens to the hot node); rebalancing: add a node mid-run and measure hit-ratio dip and recovery.

**Deliverables:** ring, router, 3-node compose setup, scaling and rebalance results.

**Exit criteria:** ring tests pass; stopping the router/nodes in any order never corrupts data; adding a node moves only the expected fraction of keys; throughput scales sensibly with nodes (or you can explain why not).

**Outcome:** a working multi-node cache with measured scaling and rebalance behaviour.

**Defend it:** "Why consistent hashing?" (Minimal key movement when the cluster changes.) "Why virtual nodes?" (Even load.) "Why no Raft?" (Not our contribution; static membership with health checks is enough for the study, and the limitation is stated.)

**Pitfalls:** running everything on one laptop and generalizing to production (state the limitation); no CPU limits so nodes steal each other's CPU; router becoming the bottleneck.

---

## PHASE 13. Replication, fault tolerance and cross-node patterns

**Goal:** survive a node failure with limited damage, and (optionally) keep prefetch learning effective when related keys live on different nodes.

**Why:** tests availability behaviour and shows a realistic distributed problem.

**Learn first:** primary/replica, asynchronous replication, failover, thundering herd after node loss.

**Build:**
- [ ] **Replication:** each key has a primary and one replica (next node on the ring). Writes go to the primary, then asynchronously to the replica. Reads go to the primary; on primary failure the router reads from the replica.
- [ ] State clearly (in docs): for a cache, replication keeps the cache **warm** and prevents a flood of backend requests; it does not provide durability. Stale reads are acceptable within TTL.
- [ ] **Failure experiments:** kill one node mid-run; measure time to detect, hit-ratio dip, backend QPS spike, and time to recover. Compare: no replication, replication, replication + singleflight. Repeat with a node returning to service (re-warming).
- [ ] **Chaos script:** automate kill/restart at a given time, log timestamps, produce a timeline graph.
- [ ] **Cross-node pattern sharing (optional, friend's #8):** problem: `product_A` on node 1, `product_A_reviews` on node 3, so node 3 never sees the preceding request and cannot predict. Option 1: the **router** observes per-session sequences and holds the transition table, sending "prefetch hint" messages to the node owning the predicted key. Option 2: nodes exchange hints directly. Measure: correct-guess rate and hit ratio with/without sharing, and the extra network messages.
- [ ] Document consistency behaviour and edge cases (what happens to in-flight writes when a primary dies; stale replica data).

**Deliverables:** replication, chaos script, failure timeline results, optional hint-sharing with measurements.

**Exit criteria:** killing a node never produces wrong answers; the system keeps answering; recovery times and backend spikes are measured for each variant; limitations stated.

**Outcome:** a demonstrable fault-tolerance story with numbers.

**Defend it:** "What happens when a node dies?" (Detection delay, replica takes over, measured dip and recovery.) "Why async replication?" (Latency; cached data is rebuildable.) "Is it consistent?" (Eventually, within TTL; stated trade-off.)

**Pitfalls:** claiming strong consistency; replicas filling cache space with duplicate data without measuring the capacity cost (measure it and report).

---

## PHASE 14. Full evaluation

**Goal:** run the complete, pre-registered experiment set and produce final graphs, tables and statistics.

**Why:** this is what makes the work research-grade and defensible.

**Learn first:** paired comparisons, confidence intervals via bootstrapping, Wilcoxon signed-rank test, reproducibility practice.

**Build:**
- [ ] Freeze code at a git tag. Run everything from `scripts/run_all_experiments.sh`. Save raw CSVs and the commands.
- [ ] Execute the experiment matrix (Appendix D).
- [ ] **Statistics:** for simulator runs across many traces, compare policies **paired by trace and cache size**; report mean, median, 10th percentile and worst case of miss-ratio change relative to a baseline; add bootstrap confidence intervals; use a signed-rank test for "A better than B across traces". For system runs: at least 5 repetitions per configuration; report median and spread; exclude warm-up.
- [ ] **Robustness metric:** worst-case miss-ratio increase over FIFO for every policy.
- [ ] **Overhead table:** CPU, memory, per-decision microseconds, throughput loss for each learned component.
- [ ] **Sensitivity:** cache size, K (sample size), model size, training-trace amount, margin parameter, confidence threshold, number of nodes.
- [ ] **Generalization test:** train on one trace family, test on a different one; report degradation.
- [ ] **Threats to validity** section (see Appendix F).
- [ ] **Artifact package:** README with exact steps to reproduce every figure; Docker image; seeds; download scripts for traces.

**Deliverables:** results folder with all CSVs, figures, tables, a "results.md" answering H1 to H5 with evidence.

**Exit criteria:** every claim in the paper maps to a figure or table; a fresh clone plus the README reproduces the key figures; negative results are included.

**Outcome:** a complete, honest evidence base.

**Defend it:** "How do you know it's not noise?" (Paired tests, confidence intervals, repeated runs.) "Is it reproducible?" (Scripts, seeds, tagged code, containers.)

**Pitfalls:** cherry-picking traces; averaging away failures; changing code between experiments; comparing runs on different hardware states.

---

## PHASE 15. Observability and demo

**Goal:** a clear live demonstration and basic monitoring.

**Why:** examiners and interviewers remember a demo.

**Build:**
- [ ] `/metrics` endpoints in Prometheus format on nodes and router (hit ratio, p50/p95/p99, evictions, prefetch accuracy, wasted prefetches, guard state, node health).
- [ ] Grafana dashboard (import-able JSON in `deploy/`).
- [ ] **Demo script (10 minutes):** start 3 nodes; run a workload with the baseline policy; switch to the learned/unified policy and show the hit-ratio line; kill a node live and show the dip and recovery; corrupt the model live and show the guard falling back; show the final comparison graphs.
- [ ] **Backup plan:** a recorded video of the demo and screenshots in case live demo fails.
- [ ] README quick-start: one command to bring the demo up (`docker compose up`).

**Deliverables:** dashboard, demo script, recorded backup, quick-start.

**Exit criteria:** someone else can run the demo from the README in under 15 minutes.

**Outcome:** a presentable, reliable demo.

**Pitfalls:** building a heavy custom UI; depending on live internet; not rehearsing the failure demo.

---

## PHASE 16. Paper, report, repository and defense preparation

**Goal:** turn the work into a paper, a project report, a polished repo, and prepared answers.

**Why:** the same evidence serves the final-year report, a possible workshop/conference submission, a master's application, and interviews.

**Build:**
- [ ] **Paper outline:** Abstract (problem, approach, findings including negative ones) -> Introduction (why caching, what gap, contributions with careful wording) -> Background -> Related Work (from Phase 1) -> Design (architecture, learned eviction, guard, prefetching, value score, distributed layer) -> Experimental Setup (workloads, baselines, metrics, hardware) -> Results (H1 to H5) -> Ablation -> Overhead and robustness -> Limitations and threats to validity -> Conclusion and future work.
- [ ] **Figures to include:** system architecture; miss-ratio vs cache size (per workload family, with OPT); headroom heat map; robustness (worst-case) bar chart; overhead table; prefetch accuracy vs waste; Mode A/B/B' comparison; failure timeline; scaling graph.
- [ ] **Venue strategy:** be realistic; target arXiv preprint plus a workshop or mid-tier conference, and release the code. Top systems venues are not a realistic target for a first project.
- [ ] **Repo polish:** README with results summary and reproduction steps, license, architecture doc, decision log, clear commit history, tagged release.
- [ ] **Viva/interview pack:** a 5-minute and 15-minute explanation; system design talk (draw the architecture on a whiteboard from memory); the Q&A bank (Appendix F); a list of "bugs I found and fixed" stories (races, lock contention, leakage, calibration).
- [ ] **Each member** must be able to explain every component, not only their own part. Do a mock viva where members question each other.

**Deliverables:** paper draft, final report, polished repository, presentation slides, mock-viva notes.

**Exit criteria:** every claim in the paper is backed by a result; a stranger can reproduce; each member can pass the Q&A bank without notes.

**Outcome:** a research-grade, interview-ready, defendable project.

---

# PART 5. APPENDICES

## Appendix A. Workload catalogue

| ID | Name | Property it tests | Expected result |
|---|---|---|---|
| W1 | Zipf (alpha 0.6-1.2) | Skewed popularity | Frequency-aware policies do well; learning has modest room |
| W2 | Uniform random | No pattern | Nothing beats anything much; learning must not win (control) |
| W3 | Loop slightly bigger than cache | LRU's worst case | LRU ~0 hits; FIFO/S3-FIFO/OPT differ |
| W4 | Hot set + scans | Cache pollution | Scan-resistant policies win |
| W5 | Popularity shift | Adaptation speed | LFU lingers; recency/adaptive policies recover |
| W6 | Viral burst | Sudden change | Adaptive/learned policies may react faster |
| W7 | Session-dependent chains | Prefetchable structure | Prefetching should help |
| W8 | Variable size and miss cost | Value-score terms | Unified score may help |
| W9 | Combined W7 + W8 | Joint decision | The main Mode A/B/B' test |
| R1..Rn | Real traces (Twitter, Meta, Wikimedia, Tencent/Alibaba, MSR, FIU) | Realism | The honest check |

## Appendix B. Baseline list (all must appear in final results)
FIFO, LRU, LFU, CLOCK, SIEVE, S3-FIFO, W-TinyLFU, OPT (upper bound). Optional: ARC, LeCaR, an object-level learned policy (reimplemented or via libCacheSim if available).

## Appendix C. Metric definitions
- **Hit ratio** = hits / requests (after warm-up). **Byte hit ratio** = bytes served from cache / bytes requested.
- **Miss ratio reduction over FIFO** = (MR_FIFO - MR_policy) / MR_FIFO.
- **Worst-case degradation** = max over traces of (MR_policy - MR_FIFO) / MR_FIFO.
- **AMAT** = hit_ratio x hit_time + miss_ratio x miss_time.
- **p50/p95/p99 latency** from an HdrHistogram, open-loop load.
- **Throughput** = completed requests per second at steady state.
- **Overhead:** CPU %, resident memory, microseconds per decision, throughput loss versus the no-model policy.
- **Prefetch accuracy** = useful prefetches / total prefetches. **Coverage** = misses avoided / misses without prefetch. **Wasted bytes** = bytes of prefetched items never used. **Timeliness** = share of useful prefetches that arrived before the request.
- **Recovery time** (failure tests) = time from node kill until hit ratio returns to within 5% of its pre-failure value.
- **Backend load** = backend requests per second.

## Appendix D. Experiment matrix (pre-registered)

| Block | Question | Variables | Metrics |
|---|---|---|---|
| E1 Headroom | Where is there room beyond heuristics? | all workloads x all baselines x cache sizes | miss ratio, gap to OPT |
| E2 Learned eviction | H1 | model (LR, GBDT), label, K, workloads | miss ratio vs best heuristic, worst case |
| E3 Cost | H4 | model, K, concurrency | microseconds/decision, CPU, throughput |
| E4 Guard | H5 | fault type, margin, sample rate R | hit ratio over time, worst case |
| E5 Prefetch | H2 | min confidence, cap, fixed vs adaptive | accuracy, coverage, waste, p99 |
| E6 Unified score | H3 | mode A/B/B', margin, V-term ablation | hit ratio, byte hit, AMAT, waste |
| E7 Distributed scaling | scaling | nodes 1,2,3,5; skew | throughput, latency, hit ratio |
| E8 Failure | availability | no repl / repl / repl + singleflight | detection time, dip, backend spike, recovery |
| E9 Generalization | drift | train family vs test family | degradation |
| E10 Cross-node hints (optional) | #8 | hints on/off | correct-guess rate, hit ratio, extra messages |

Rules: same hardware and settings across compared runs, simulator results over many traces, system results at least 5 repetitions, seeds recorded, warm-up excluded, every deviation logged.

## Appendix E. Risk register and fallbacks

| Risk | Likelihood | Fallback |
|---|---|---|
| Learned eviction does not beat S3-FIFO/SIEVE | High | Report as a conditional/negative result; use cache-level learning arm; emphasize guard, prefetch, value score, system and evaluation |
| Public traces show no prefetch benefit | Medium | Use session-structured workloads and block traces with sequential access; report honestly; present the conditions where prefetching helps |
| Variable size/cost gives no gain for unified score | Medium | Report that B equals A on those inputs; the ablation explains why |
| Distributed part consumes too much time | Medium | Fall back to Tier 1/2; keep the static-membership design |
| Simulator and system disagree | Medium | Debug using the golden test; this is a valuable finding if explained |
| Not enough compute for many experiments | Medium | Reduce cache sizes and traces but keep the protocol; log the change |
| Scope creep (Raft, LSTM, ONNX, fancy UI) | High | Refer to non-goals in 1.6 |
| Citation errors | Medium | Verify every reference by opening it |

## Appendix F. Defense question bank (practice until each can be answered in 60 seconds)

**Idea and positioning**
1. What is the problem and why does it matter at scale?
2. Is this new? (No claim of "first"; what exactly do we add?)
3. Why not just use LRU, S3-FIFO or SIEVE?
4. What did the S4-FIFO / LAH paper change in how you designed this?
5. What if the model never beats the best heuristic?

**ML**
6. What are your features and why is each available at decision time?
7. How did you avoid data leakage?
8. Why logistic regression/GBDT and not deep learning?
9. Why judge by miss ratio and not accuracy? (Objective mismatch.)
10. Why calibrate probabilities?
11. How do you deploy the model into Go without Python?

**Systems**
12. How does LRU work in O(1)? How does LFU?
13. Why shard the map? What did you measure?
14. How do you prevent a cache stampede?
15. What is a race condition and how did you test for it?
16. Why open-loop load testing? What is coordinated omission?
17. How does sampled eviction work and why is it needed?

**Distributed**
18. Explain consistent hashing and virtual nodes.
19. What happens when a node dies mid-request?
20. Why replication in a cache, and what consistency do you offer?
21. Why didn't you implement Raft?
22. What is a hot key and what did you do about it?

**Evaluation**
23. How do you know the simulator is correct?
24. How do you know the result is not noise?
25. What are the threats to validity?
26. What would you do with six more months?

**Threats to validity (use in the paper):** limited trace diversity; synthetic workload realism; all nodes on one machine (shared CPU, no real network); fake backend latency model; model trained on specific traces may not generalize; hyperparameters tuned on a subset; single-hardware measurements; absence of production deployment.

## Appendix G. Reference list with verification status

**Held by the builder (full text available):** Catcher+ (Zhou, Wang, Shi, Feng; IEEE Trans. Computers, vol. 73 no. 1, 2024); RoCoCache (Chen et al.; IEEE/ACM Trans. Networking, vol. 33 no. 2, 2025); EdgeFlow (Zhang et al.; ICDCS 2026); CXL KV-cache scheduling (Wang et al.; INFOCOM Workshops CNC 2026); UMap (Peng et al.; MCHPC 2019); AI-Driven Smart Caching (STCR 2025; weak, use only as a cautionary example, do not rely on its numbers).

**Opened and read during planning (details confirmed):** 3L-Cache (Zhou et al.; USENIX FAST 2025); GL-Cache (Yang et al.; FAST 2023); Learning-Augmented Heuristics / S4-FIFO (Xia et al.; USENIX OSDI 2026).

**Bibliographic details seen in the OSDI 2026 and Catcher+ reference lists; open each paper before citing:** LRB (Song et al.; NSDI 2020); HALP (Song et al.; NSDI 2023); S3-FIFO (Yang et al.; SOSP 2023); SIEVE (Zhang et al.; NSDI 2024); LHD (Beckmann et al.; NSDI 2018); TinyLFU (Einziger et al.; ACM TOS 2017); ARC (Megiddo and Modha; FAST 2003); LeCaR (Vietri et al.; HotStorage 2018); CACHEUS (Rodriguez et al.; FAST 2021); GDSF (Cherkasova 1998 tech report); SHARDS (Waldspurger et al.; FAST 2015); Twitter cache cluster study (Yang et al.; OSDI 2020); CacheLib (Berg et al.; OSDI 2020); Glider (Shi et al.; MICRO 2019); Hashemi et al., Learning Memory Access Patterns (ICML 2018).

**Unverified, from the friend's document (verify or drop):** DEAP Cache (arXiv 2009.09206); A Joint Learning Approach to Hardware Caching and Prefetching (arXiv 2510.10862); Hawkeye (ISCA 2016); HALP's quoted percentages; consistent hashing (Karger et al. 1997); Raft (Ongaro and Ousterhout 2014).

## Appendix H. Beginner debugging checklist (use whenever results look wrong)
1. Does a hand-made 6-request trace give the answer you computed by hand?
2. Does OPT beat or tie every policy? If not, the simulator or OPT has a bug.
3. Did you exclude warm-up?
4. Is the model evaluated on future data only (time split)?
5. Does the Go cache give the same miss ratio as the simulator on the same trace?
6. Is `go test -race` clean?
7. Are you comparing policies on identical traces, cache sizes and hardware state?
8. Did the load generator run open-loop, and was the CPU shared fairly (limits set)?
9. Are the features at decision time identical offline and online?
10. Are probabilities calibrated before multiplying them in the value score?

## Appendix I. Phase order at a glance

| Phase | Name | Tier |
|---|---|---|
| 0 | Environment and fundamentals | 1 |
| 1 | Literature review and experiment protocol | 1 |
| 2 | Workloads and traces | 1 |
| 3 | Simulator, classic policies, OPT | 1 |
| 4 | Modern baselines and headroom gate | 1 |
| 5 | Go single-node cache engine | 1 |
| 6 | Server, backend, benchmark harness | 1 |
| 7 | Telemetry and dataset pipeline | 1 |
| 8 | Learned eviction | 1 |
| 9 | Safety guard and fallback | 1 |
| 10 | Predictive prefetching | 2 |
| 11 | Unified value score and mode switch | 3 |
| 12 | Distributed layer | 2 |
| 13 | Replication, fault tolerance, cross-node patterns | 2 (hints optional, 3) |
| 14 | Full evaluation | 1 to 3 |
| 15 | Observability and demo | 3 |
| 16 | Paper, report, repo, defense | all |

*End of blueprint. Start with Phase 0 using the prompt template in Section 0.3.*
