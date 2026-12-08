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

## 7. Metrics

Definitions follow Appendix C of the blueprint. A "cell" is one workload or trace, one cache size and one capacity mode.

### 7.1 Miss ratios

- Object miss ratio = misses / requests. Byte miss ratio = bytes missed / bytes requested. Both are computed after warm-up (Section 9) and both are reported in every cell. A hit ratio is one minus the matching miss ratio.
- A difference between two ratios is stated in percentage points. A reduction is relative and stated in percent. Every number in a table or sentence says which one it is.
- ASSUMPTION: for object-count capacity the object miss ratio is the headline. For byte capacity both ratios are headline, and a claim is made and judged separately for each. The favourable one is never chosen after the results are seen.

### 7.2 Reduction over FIFO

- Form A (Appendix C): (MR_FIFO - MR_p) / MR_FIFO. It has no lower limit: a policy with twice FIFO's miss ratio scores -1 and one with three times scores -2.
- Form B (bounded; the formula is this protocol's own definition, in the spirit of the bounded scales used in [S3-FIFO] and [SIEVE]): if MR_p <= MR_FIFO then (MR_FIFO - MR_p) / MR_FIFO, otherwise -(MR_p - MR_FIFO) / MR_p. The range is -1 to 1.
- ASSUMPTION: threshold decisions (Section 13) and worst-case degradation use Form A. Form B is reported next to it for plots and for averages across traces, so that one very bad trace cannot hide the rest.
- A cell where MR_FIFO is 0 has no reduction. It is listed, not dropped silently.
- "Change against the best heuristic" uses the same two forms with MR_best in place of MR_FIFO. How the best heuristic is chosen is fixed in Section 13.

### 7.3 Summaries over a set of traces

For a policy, over the per-trace values of Section 10, report the mean, the median, the worst case and the 10th percentile of the reduction. The worst case is the Appendix C worst-case degradation, the maximum over traces of (MR_p - MR_FIFO) / MR_FIFO. The 10th percentile is the low tail of the reduction, computed with linear interpolation (the default of numpy.percentile). [S4-FIFO] summarises robustness in a similar way (author-used).

### 7.4 Gap to an offline reference

Gap = (MR_p - MR_ref) / MR_ref, where MR_ref is OPT or Belady-size as allowed by Section 4. Belady-size is not an upper bound, so a negative gap is possible and is reported as it is.

### 7.5 System metrics

Prefetch accuracy, coverage, wasted bytes, timeliness, recovery time, backend load, AMAT, p50/p95/p99 latency, throughput and overhead (CPU, resident memory, microseconds per decision, throughput loss against the no-model policy) are defined in Appendix C and used unchanged. Latency comes from an HdrHistogram under open-loop load.
- ASSUMPTION: hit_time and miss_time for AMAT are medians measured on the system in the run condition they describe and recorded in results/ENVIRONMENT.md. Simulator AMAT uses those values and is labelled "model estimate".

## 8. Cache sizes

- Six sizes: 0.1%, 1%, 5%, 10%, 20% and 40% of the footprint of the prepared trace. For object-count capacity the footprint is the number of unique objects. For byte capacity the footprint is the total bytes of the unique objects.
- ASSUMPTION: an object's size for the footprint is its size at its first request, and an object-count capacity is the fraction times the footprint, rounded up to a whole number. With the floor of Section 6.4 (100,000 unique objects) the smallest size is then at least 100 objects.
- Synthetic workloads use the same six fractions of their own footprint.
- Every policy in a comparison uses the same capacity. A size is never chosen per policy.
- Cells below the floor of Section 6.4 are excluded and listed.
- ASSUMPTION: system tests (E3, E4 and the tolerance test of Section 11) use three of the six sizes, 1%, 10% and 40%, because system runs need at least 5 repetitions each and the full set is too slow.

## 9. Warm-up

- The warm-up is the first 10% of the requests of the prepared trace: requests with index below floor(0.1 x N), where N is the number of requests. The same boundary applies in the simulator and in the system.
- During warm-up policies run and learn as normal. Only counting starts at the boundary: hit and byte counters, latency histograms and overhead counters are reset there.
- All policies in a comparison are scored over the same window, from the boundary to the end. OPT and Belady-size run over the whole trace and are scored over that same window.
- Until its first model exists, a learned policy runs the fallback heuristic fixed in Phase 8. Requests served by the fallback after the boundary count against the learned policy.
- A second figure is reported beside the main one for every learned policy: the result from the request where its first model started deciding, to the end ("post-model window"). It never replaces the main figure.
- ASSUMPTION: if the first model starts deciding after the boundary, the cell is labelled "model late". It is kept, not removed, and the post-model figure is the one to read next to it.

## 10. Runs, seeds and statistics

- A deterministic policy gets one run per cell: FIFO, LRU, LFU (with the tie rule of Section 4), CLOCK, SIEVE, S3-FIFO, W-TinyLFU with fixed hash seeds, OPT and Belady-size.
- Any policy that samples, draws random numbers or learns gets 5 seeds per cell. This includes the learned policies, the cache-level arm, and any optional row that is random. The per-cell value is the mean of the 5 runs, and the minimum and maximum are reported.
- ASSUMPTION: the policy seeds are 1, 2, 3, 4 and 5. They are written in the results, never replaced and never dropped. The seed of a synthetic workload is recorded separately (Section 5.1).
- Unit of analysis: one trace (a synthetic workload instance or a real prepared trace). The six cache sizes of one trace are summarised into one value per trace by the rule of Section 13, because sizes within a trace are not independent.
- ASSUMPTION: confidence intervals are 95% percentile bootstrap intervals with 10,000 resamples, resampling traces with replacement, with a fixed bootstrap seed that is recorded.
- Significance uses the Wilcoxon signed-rank test over paired per-trace values, with Holm correction. The family of tests and the set of traces are fixed in Section 13.
- ASSUMPTION: the test is run only if there are at least 6 units, because with 5 pairs the smallest possible exact two-sided p-value is 2/32 = 0.0625, which can never be below 0.05. Section 13 must also choose the family size so that the smallest possible p-value is below the strictest Holm threshold. If that cannot be met, the claim is descriptive and says so.
- System results use at least 5 repetitions, reported as the median with the minimum and maximum, on the same hardware, with results/ENVIRONMENT.md current (P4).
- No repetition is dropped. A crashed repetition is reported as a failure (P2).

## 11. Agreement between simulator and system (amendment A5b)

### 11.1 Golden test

Under the conditions of amendment A4 (one shard, no TTL, object-count capacity, no sampling, no randomness) the simulator and the server must produce exactly the same sequence of hit or miss outcomes and evicted keys on the golden trace. There is no tolerance.

### 11.2 Statistical agreement

- Tolerance: 0.5 percentage points, absolute (not relative), of object hit ratio, computed after warm-up (Section 9). In a byte-capacity run the byte hit ratio is held to the same limit.
- Coverage: at least 3 prepared traces and the 3 system sizes of Section 8, with 5 repetitions of the server per cell.
- ASSUMPTION: at least one of the three traces is a real trace.
- Policies: every deterministic baseline that exists in both the simulator and the server, with no exceptions. A learned policy joins once it exists in both, using one frozen model file loaded by both.
- ASSUMPTION: the criterion is that the mean of the 5 server repetitions is within 0.5 points of the simulator value, and the largest single-repetition difference is reported next to it. A single repetition outside 0.5 points is not a failure by itself.
- Conditions: same prepared trace, same capacity mode and size, same warm-up boundary, replay in trace order, no TTL. The server configuration for this test (shard count and any other setting) is fixed in Phase 6, recorded in the test, and the 0.5-point limit applies to that configuration.
- If a cell is outside the limit, work stops and the difference is treated as a bug until explained. The limit is not widened after seeing results. Widening it is a DEVIATION with its reason. A re-test after a fix is allowed, and both runs are logged.

## 12. Offline references and the relaxed-Belady label (amendment A5c)

### 12.1 Time unit

Time is the index of a request in the prepared trace. For an object o at time t, next(o, t) is the index of the next request for o after t, and infinite if there is none. This holds for byte capacity as well.
- ASSUMPTION: distances are counted in requests and not in bytes, so that one definition works for both capacity modes.

### 12.2 OPT (Belady)

Used only with object-count capacity on uniform-size views of the trace (amendment A1a). On a miss with a full cache it evicts the cached object with the largest next(o, t). Objects with no future request go first.

### 12.3 Belady-size

An offline reference, not an upper bound (amendment A1b, [Berger2018]). On eviction it removes the object with the largest value of (next(o, t) - t) x size. Objects with no future request go first, largest size first, and then the least recently used. An object larger than the cache is not admitted and counts as a miss.
- ASSUMPTION: every other missed object is admitted, and as many objects are evicted as are needed to make room.
No result, table or sentence may call Belady-size "optimal", "the bound" or "the upper limit".

### 12.4 Relaxed-Belady label L2

The idea comes from the relaxed Belady rule of [LRB]: an object whose next request is far enough away is an acceptable victim, even if it is not the farthest one. The definition below is this protocol's own and is not a copy of the paper's. Other labels of Phase 8 are fixed there, before any model is trained.

1. On the training traces only, as defined by the Phase 8 split, run Belady-size at the target cache size.
2. After the warm-up boundary of Section 9, record for each eviction the distance d = next(victim, t) - t. Evictions whose victim has no future request are not recorded.
3. The boundary B is the smallest recorded d. If nothing was recorded, no L2 label exists for that cell and the cell is reported as such.
4. For an object o sampled at time t, the label is 1 ("needed soon") if next(o, t) - t <= B, and 0 otherwise. An object with label 0 is an acceptable victim.
5. The fraction of label 1 is recorded for each training trace, so that a boundary that has become extreme can be seen.
- ASSUMPTION: B is the smallest recorded distance. This makes every Belady-size victim satisfy label 0. A smallest value is sensitive to one outlier, which is why step 5 exists. A different rule (for example a low percentile) is a DEVIATION.

Rules for the label:
- B is computed from training data only and never from the traces or cache sizes on which a claim is made (P3, E9).
- L2 is called "relaxed-Belady label", never "optimal label".
- Any change to a label after model training has started is a DEVIATION.