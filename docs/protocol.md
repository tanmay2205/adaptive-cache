# Experiment protocol

Status: DRAFT. This file becomes binding when the git tag protocol-v1 is created at the end of Unit 1. Until then it is written in steps: Sections 1 to 6 first, then Sections 7 to 18. After the tag, every change is a DEVIATION (Section 17).

Labels used in this file:
- ASSUMPTION: a choice that the literature and the blueprint do not settle. It is frozen with the rest of the protocol, and changing it later is a DEVIATION.
- Author-reported: a number taken from a paper and not measured by us.
- A name in square brackets, such as [S3-FIFO], is a row in docs/REFERENCES.md.

## 1. Ground rules

- P1. This protocol is written before any experiment is run, so the tests cannot be tuned to flatter the idea.
- P2. Results are reported either way: wins, ties, losses and failures (Section 14).
- P3. Nothing is tuned on test data. Any setting chosen by looking at results is chosen on training or validation traces, never on the traces and cache sizes where a claim is made.
- P4. Performance numbers (latency, throughput, CPU, memory) count only if the builder ran the command and pasted the output, system runs use at least 5 repetitions, and results/ENVIRONMENT.md is current (amendment A6).
- P5. Wording is "we propose and evaluate". No document claims to be first, novel or better than the state of the art.
- P6. OPT and Belady-size are offline references. They are never a baseline that a learned policy is required to beat (amendment A1).
- P7. A hypothesis whose component is not built by the end of the project is reported as "not tested", never as supported (amendment A2).

## 2. Research question

Under which workload conditions do learned eviction and cost-aware predictive prefetching reduce miss ratio and tail latency compared with strong modern heuristic baselines, and what computational, memory and network overhead do they add?

The framing is "when and at what cost", never "AI is better".

## 3. Hypotheses

"Learned eviction" means the policies of Phase 8: a logistic regression model and a small gradient boosted tree model that score K sampled candidates and evict the lowest reuse probability. The cache-level arm of Phase 8 (a model that picks parameter settings of a heuristic periodically) is a comparison arm, not a subject of H1.

H1. A learned eviction policy reduces miss ratio over the best heuristic baseline on some workloads (those with patterns a heuristic cannot capture), and does not help on others.
- Tested by block E2 (Appendix D of the blueprint). Tier 1.
- Could be disproved by: (a) no workload and no real trace on which the learned policy meets the "learning helps" rule of Section 13 against the best heuristic; or (b) the rule being met on W2 (uniform random, a control with no pattern), which is not a win but a sign of a bug or data leakage and must be investigated before any claim is made.

H2. Predictive prefetching reduces misses and p99 latency when requests have predictable follow-on relationships (for example product -> reviews), and increases waste when they do not.
- Tested by block E5. Needs Phase 10 (Tier 2).
- Could be disproved by: (a) no reduction in misses or in p99 latency on W7 (session-dependent chains) that meets the thresholds of Section 13, compared with the same system without prefetching; or (b) the waste ratio (wasted bytes divided by prefetched bytes) on W1 or W2 not being higher than on W7.

H3. A unified value score (one score deciding both eviction and prefetch admission) wastes less cache space and fewer prefetches than separate rules, especially with variable object sizes and miss costs.
- Tested by block E6. Needs Phase 11, which is optional (amendment A3).
- Could be disproved by: on W8 and W9, wasted bytes not lower and hit ratio, byte hit ratio and AMAT not better than with separate rules, judged by the thresholds of Section 13. Because real traces have no miss costs (Section 5.3), H3 is tested on synthetic workloads only.

H4. The overhead of model inference stays small enough (microseconds per decision, negligible throughput loss) to be worth the gain.
- Tested by block E3. Tier 1.
- Could be disproved by: measured microseconds per decision or throughput loss versus the no-model policy above the limits of Section 13, or a gain smaller than the overhead when both are expressed in AMAT.

H5. A safety guard keeps the worst-case result close to the baseline even when the model is wrong.
- Tested by block E4. Tier 1.
- Could be disproved by: under injected model faults, the worst-case degradation of the guarded policy versus the baseline exceeding the margin of Section 13.

## 4. Baselines

All rows must appear in the final results (blueprint Appendix B). Settings are fixed once, before any experiment, and recorded in the baseline configuration of Unit 4.

| Name | Role | Capacity mode | Defined by |
|---|---|---|---|
| FIFO | reference for miss ratio reduction | object-count and byte | textbook |
| LRU | baseline | object-count and byte | textbook |
| LFU | baseline; ties evict the least recently used among minimum-frequency items (amendment A4) | object-count and byte | textbook |
| CLOCK | baseline | object-count and byte | textbook |
| SIEVE | baseline | object-count and byte | [SIEVE] |
| S3-FIFO | baseline | object-count and byte | [S3-FIFO] |
| W-TinyLFU | baseline; window, main, count-min sketch and doorkeeper, or a documented simplified faithful version | object-count and byte | [TinyLFU] |
| OPT (Belady) | offline reference; used only with object-count capacity on uniform-size views of traces (amendment A1a) | object-count, uniform sizes | Belady |
| Belady-size | offline reference, not an upper bound; used for variable-size or byte-capacity runs (amendment A1b); exact definition in Section 12 | byte or variable size | Section 12 |

Optional rows, run on all workloads or on none: ARC [ARC], LeCaR [LeCaR], an object-level learned policy reimplemented in the style of [LRB] (or taken from libCacheSim if available), and the cache-level arm described in Section 3. If an optional row is run, it is run on every workload and cache size.

Rules:
- B1. Each baseline has one fixed default configuration, taken from its paper, with no per-trace tuning.
- B2. Each baseline is implemented from the paper's pseudocode, not from memory, and validated against libCacheSim where it is available (Phase 4).
- B3. The set of heuristics "H" is every row above except OPT and Belady-size, plus any optional row that was run. The "best heuristic" of a trace and cache size is chosen from H by the rule of Section 13. The learned policies and the cache-level arm are not members of H.

## 5. Workloads

### 5.1 Synthetic workloads

Expected results are the blueprint's expectations, not findings.

| ID | Name | Property it tests | Expected result |
|---|---|---|---|
| W1 | Zipf (alpha 0.6, 0.8, 1.0, 1.2; four instances) | skewed popularity | frequency-aware policies do well; learning has modest room |
| W2 | Uniform random | no pattern | nothing beats anything much; learning must not win (control) |
| W3 | Loop slightly bigger than the cache | LRU's worst case | LRU gets almost no hits; FIFO, S3-FIFO and OPT differ |
| W4 | Hot set plus long one-time scans | cache pollution | scan-resistant policies win |
| W5 | Popularity shift | adaptation speed | LFU lingers; recency and adaptive policies recover |
| W6 | Viral burst | sudden change | adaptive or learned policies may react faster |
| W7 | Session-dependent chains | prefetchable structure | prefetching should help |
| W8 | Variable size and variable miss cost | value-score terms | the unified score may help |
| W9 | W7 combined with W8 | joint decision | the main test of the unified score |

Generator parameters (universe size, length, session probabilities, size and cost distributions) are fixed in Unit 2, recorded together with the seed before any policy runs on the workload, and changing them after any policy has run is a DEVIATION.

### 5.2 Real traces

At least three real traces from at least three different sources are used in the headline results. All are public. Licence status below is what was read on the web pages; it is re-read on the day of download.

| ID | Source | Type and year | Terms as stated | Status |
|---|---|---|---|---|
| R1 | Twitter Twemcache clusters [Twitter-OSDI20] | key-value, 2020 | CC BY 4.0 on the repository page; attribution required | selected |
| R2 | MSR Cambridge | block, 2007 | SNIA Trace Data Files Download License | selected |
| R3 | Tencent Block Storage (OSCA paper) | block, 2018 per the SNIA page | SNIA Trace Data Files Download License | selected |
| R4 | Alibaba block traces | block, 2020 | page states "CC-4.0" and links to the CC BY 4.0 page | reserve |
| R5 | Wikimedia CDN | object, 2019 | not seen | reserve |
| R6 | Meta key-value (2022) and CDN (2023) | key-value and object | not seen | reserve |

- A reserve trace is used only if a selected trace is rejected by Section 6 or cannot be downloaded, and only after its terms have been read. Replacing a selected trace is logged.
- CloudPhysics traces are not public and are not used. FIU traces have not been checked.
- Which files of a source are used (which cluster, volume or part) is decided in Unit 2, written down with the reason before any policy runs on them, and must not use miss ratio results.
- Block traces are converted to the common trace format by mapping a block address to a key. The block size and the splitting of requests that span several blocks are fixed in Unit 2 before any policy runs.
- Trace data files are never committed to git; only download scripts and manifests are.

### 5.3 What real traces lack

- No selected real trace has a miss cost, so miss cost takes a constant documented default. ASSUMPTION: claims about the value score (H3) are drawn from W8 and W9 only.
- No selected real trace has a session id. ASSUMPTION: prefetch results on real traces are exploratory unless a session proxy (for example the client id in R1) is validated in Unit 2, and H2 is judged on W7 and W9.

## 6. Preparing real traces: the subsampling rule

Real traces can be longer than a simulator and a 5-repetition system test can handle, so each is reduced once, by sampling objects and not by cutting the trace. Sampling happens once, in Python. The simulator and the Go server read the same sampled files, so no hash function is implemented in Go.

### 6.1 Key-hash sampling

1. Read the trace in stored order. Ties in time keep file order. Objects are identified by the key field of the common trace format.
2. Hash each key with MurmurHash3, 32-bit variant, seed 0, over the key as written in the trace file encoded as UTF-8. Python's built-in hash() is not allowed because its values change from one process to the next. The exact library call is checked in Unit 2 against the library's documentation and a published test vector.
3. Let h be the hash as an unsigned 32-bit integer, h24 the lowest 24 bits of h, and P = 2^24.
4. Keep a request if and only if h24 < P / 2^k for an integer k from 0 to 24. The sampling rate is then R = 2^-k. A kept object keeps all of its requests in their original order, so reuse behaviour of kept objects is unchanged. Halving the rate keeps a subset of the previous sample.
5. Choose k in one counting pass: for each k count the requests whose h24 is below P / 2^k, and take the smallest k whose count is at most 5,000,000 requests. If the full trace has at most 5,000,000 requests, k = 0 and nothing is sampled. If no k up to 24 works, the trace is rejected. ASSUMPTION: the cap is 5,000,000 requests per trace.
6. Alternative rejected: keeping the first N requests, because the start of a trace is dominated by warm-up and by one time of day.

### 6.2 Session-id sampling

Used for prefetch tests, on traces that carry a session id. Steps 2 to 5 are the same, with the hash taken over the session id. All requests of a kept session are kept. Key-hash sampling must not be used for prefetch tests, because it removes the follow-on requests that prefetching depends on.

### 6.3 Where sampling applies

Sampling applies to real traces only. A synthetic workload that is too long is generated again at a smaller size and is not sampled.

### 6.4 Floors

- A prepared trace with fewer than 100,000 unique objects is rejected and listed as rejected. ASSUMPTION: the floor is 100,000 unique objects, following the S4-FIFO paper's rule of dropping traces below that size [S4-FIFO].
- A cache size whose capacity is below 100 objects is not run and is listed as excluded. For byte capacity this means a cache that could hold fewer than 100 objects of the trace's median object size. ASSUMPTION: the floor is 100 objects. With the six sizes of Section 8 and the trace floor above, the smallest size of any accepted trace holds at least 100 objects in object-count mode.

### 6.5 Cache sizes on sampled traces

Cache sizes are fractions of the sampled trace's own footprint (Section 8), so the capacities are not rescaled by R. Sampling a trace by objects and sizing the cache from the sampled trace's footprint is the approach used by [S3-FIFO] and by [SHARDS] for scaled-down simulation.

### 6.6 What sampled traces do not carry

- Replay is in request order. Time stamps of a sampled trace are not used as an arrival rate, because the original rate is unknown after sampling. ASSUMPTION: TTL is not modelled, because the trace format of the blueprint (Section 3.4) has no TTL field; any TTL in a real trace is ignored and this is stated as a limitation.
- For each prepared trace a small manifest records: source file name, full request count, full unique-object count, hash name and seed, k, sampled request count, sampled unique-object count, the version of the sampling tool (git commit), and the date from Get-Date.

### 6.7 Checking the sampling

[SHARDS] validated this kind of sampling for LRU on equal-size block traces, and for ARC on one trace. Variable sizes, byte capacity and learned policies are our extension and are not validated by it. So for each sampled real trace whose full length is small enough to simulate in full, we run FIFO, LRU and S3-FIFO on both the full trace and the sampled trace at the six sizes of Section 8, and report the absolute difference in miss ratio for every cell. ASSUMPTION: if the median absolute difference over these cells exceeds 2 percentage points, which is the average error that [SHARDS] reports for LRU at a 0.1% rate (author-reported), the results on that trace are labelled indicative only. This is a report, not a gate: no result is removed because of it.