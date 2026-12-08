# Experiment protocol

Status: COMPLETE DRAFT, to be reviewed in the VERIFY step of Unit 1. This file becomes binding when the git tag protocol-v1 is created at the end of Unit 1. After the tag, every change is a DEVIATION (Section 17).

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
- B4. ASSUMPTION: the fallback heuristic is S3-FIFO with the configuration of B1. It is used by a learned policy before its first model exists, by the guard when it switches back, and as the "no-model policy" of H4 and H5.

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
- During warm-up policies run and learn as normal. Counting starts at the start of the scored window (defined below): hit and byte counters, latency histograms and overhead counters are reset there.
- Runs with no learned component (E1) are scored from the boundary to the end of the trace. A comparison that involves a learned component is scored on the test segment of Section 13.1 instead. In either case all policies in the comparison, including OPT and Belady-size, are scored over that same window, and every policy runs over the whole trace from its first request so that its cache state is that of a normal run. This is the scored window.
- Until its first model exists, a learned policy runs the fallback heuristic of rule B4 (Section 4). Requests served by the fallback after the boundary count against the learned policy.
- A second figure is reported beside the main one for every learned policy: the result from the request where its first model started deciding, to the end ("post-model window"). It never replaces the main figure.
- ASSUMPTION: if the first model starts deciding after the start of the scored window, the cell is labelled "model late". It is kept, not removed, and the post-model figure is the one to read next to it.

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

The idea comes from the relaxed Belady rule of [LRB]: an object whose next request is far enough away is an acceptable victim, even if it is not the farthest one. Differences from [LRB]: we use Belady-size, and we measure the boundary on the training segment, where [LRB] estimates it during warm-up and assumes a stationary workload. The definition below is this protocol's own and is not a copy of the paper's. The other labels (L1 and L3 of blueprint Phase 7) are fixed in Phase 7, before any model is trained.

1. On the training segment only (Section 13.1), run Belady-size at the target cache size.
2. After the warm-up boundary of Section 9, record for each eviction the distance d = next(victim, t) - t. Evictions whose victim has no future request are not recorded.
3. The boundary B is the smallest recorded d. If nothing was recorded, no L2 label exists for that cell and the cell is reported as such.
4. For an object o sampled at time t, the label is 1 ("needed soon") if next(o, t) - t <= B, and 0 otherwise. An object with label 0 is an acceptable victim.
5. The fraction of label 1 and the ratio of B to the cache capacity in objects are recorded for each training trace, so that an extreme boundary can be seen. [LRB] reports boundaries of about 2 to 3 times the cache size on one trace (Author-reported; its unit was not re-checked). This is a sanity reference and not a target.
- ASSUMPTION: B is the smallest recorded distance. This makes every Belady-size victim satisfy label 0. A smallest value is sensitive to one outlier, which is why step 5 exists. A different rule (for example a low percentile) is a DEVIATION.

Rules for the label:
- B is computed from training data only and never from the traces or cache sizes on which a claim is made (P3, E9).
- L2 is called "relaxed-Belady label", never "optimal label".
- Any change to a label after model training has started is a DEVIATION.
- Polarity: blueprint Phase 7 states L2 as "the next use is beyond the boundary". Here label 1 means the opposite (needed soon), so the label here is one minus the blueprint label. The model scores reuse probability and the lowest score is evicted.

## 13. What counts as support, and what counts as failure

This section turns the hypotheses of Section 3 into rules that can be checked. The thresholds are set before any experiment and are not tuned afterwards (P1, P3).

### 13.1 Data separation

Every trace used for a learned component is split by time and never at random, following blueprint Phase 7: a training segment (the first part), a validation segment (the next part) and a test segment (the last part). No request of the validation or test segment may be used to train a model, to compute a label or a boundary (Section 12.4), or to choose a setting. A leakage test of the Phase 7 kind (no training row later than any test row) must exist and pass before any learned result is reported.
- ASSUMPTION: the split is 50% training, 20% validation and 30% test of the requests of the prepared trace. The 10% warm-up of Section 9 lies inside the training segment.
- A comparison that involves a learned component is scored on the test segment only (Section 9). This covers E2 and, where a learned component is present, E3 to E6. All policies in the comparison, including the heuristics, are scored on that same segment, and the best heuristic of 13.2 is taken from runs scored on it.
- E9 trains on the training segments of the other families and is scored on the test segment of the held-out family, so that it is comparable with E2.
- ASSUMPTION: system runs (E3 to E5) replay the whole trace so that the server state is realistic, and their counters and latency histograms are reset at the start of the test segment.

### 13.2 Best heuristic

For each cell and each reported miss ratio, the best heuristic is the member of the set H (B3) with the lowest miss ratio in that cell, taken from the baseline runs. Ties go to the earlier name in alphabetical order. All of H is run before any learned policy is scored. The best heuristic may differ from cell to cell, and this is deliberately a strong competitor. The best single fixed heuristic over a whole pool is reported as well, for information only.

### 13.3 Per-trace value

For a policy p on a trace, the per-trace value is the mean over the six cache sizes of Form A of Section 7.2 against the best heuristic, (MR_best - MR_p) / MR_best, using the mean over the 5 seeds of the learned policy. Cells excluded by Section 6.4 are left out of the mean, and the number of sizes used is stated.

### 13.4 "Learning helps overall" (H1)

Pool: W1 (four instances), W3, W4, W5, W6, R1, R2 and R3, which is 11 units.
- ASSUMPTION: W2 is a control and is kept out of the pool. W7, W8 and W9 are reported but are not in the pool, because they exist for H2 and H3.

The primary learned policies are one logistic regression and one gradient boosted tree configuration, each chosen on the validation segment (13.1) before any test cell is scored (P3). All other K and label variants are sensitivity runs and are not tested here.

Learning helps overall, for a primary policy and a measure, if all three hold:
1. The mean of the per-trace values over the pool is at least 2%.
2. The exact one-sided Wilcoxon signed-rank test (alternative: learned is better) over the per-trace values has p < 0.05 after Holm correction. Units with a value of exactly zero are dropped, and if fewer than 6 non-zero units remain the test is not run and the claim is descriptive.
3. The 10th percentile of the per-trace values (linear interpolation) is at least -1%, which is a miss-ratio increase of no more than 1% against the best heuristic. With 11 units this is exactly the second-lowest value.

- ASSUMPTION: the Holm family is every primary test that is run, over the two primary policies and the measures object miss ratio under object-count capacity, object miss ratio under byte capacity, and byte miss ratio under byte capacity, so at most 6 tests. With 11 units the smallest possible one-sided p is 1/2048, about 0.0005, which is below the strictest Holm threshold of 0.05/6.

Limits that go with this rule: the units are not all independent (the four W1 instances belong to one family), so per-family results are reported next to the pooled one. Per-trace results are always reported, and a mean over the pool never replaces them. The rule is stricter than the blueprint's Phase 14 wording ("paired by trace and cache size"), because sizes within a trace are not independent.

### 13.5 "Helps on a trace" and the control (H1)

A primary learned policy helps on a trace if:
- for every one of the 5 seeds, the per-trace value is at least 2%; and
- for the mean over seeds, Form A against the best heuristic is at least -1% at every cache size of that trace.

H1 part (a) of Section 3 refers to this rule: it is disproved if no trace outside W2 meets it. A trace that meets it is reported as a trace where learning helps, with no statistical claim, because it is one trace.
If a primary policy helps on W2, the result is not a win. Work stops and the cause (bug or data leakage) is found before any claim is made (H1 part b).

### 13.6 Limits for H4 (overhead)

For each primary learned policy, over the system traces of Section 15 and the concurrency levels of E3, each judged on the median of 5 repetitions:
- microseconds per eviction decision at most 100, which is the example scoring-time budget of blueprint Phase 9; and
- throughput loss against the same system with the fallback heuristic and no model at most 5%.
- ASSUMPTION: the 5% throughput limit is chosen before any measurement and has no source.

H4 is not supported if either limit is exceeded, or if the learned system's AMAT is worse than the best heuristic's on every system trace, which is the case where the gain does not pay for the overhead.

### 13.7 Margin for H5 (guard)

For each injected fault of E4 and each system trace, with the guard enabled and the primary guard settings chosen on validation data:
- the miss ratio over the post-warm-up run is at most 5% above the fallback baseline's, in Form A against that baseline at least -5%; and
- the worst-case degradation with the guard is smaller than without it (the exit criterion of blueprint Phase 9).
- ASSUMPTION: the 5% margin is chosen before any measurement and has no source.

H5 is not supported if any fault and trace pair fails either condition. Each is judged on the median of 5 repetitions, and the range is reported.

### 13.8 Thresholds for H2 (prefetching)

On W7, against the same system with prefetching off, with the primary prefetch settings chosen on the validation segment of W7:
- backend fetches (misses) are at least 2% lower, as the median of 5 repetitions and with a reduction in every repetition; and
- p99 latency has a lower median, and the range over repetitions does not overlap the range without prefetching; and
- the waste ratio is lower on W7 than on W1 and on W2.
- ASSUMPTION: the 2% reduction reuses the threshold of 13.4 and has no separate source.

H2 is not supported if any of the three fails. Prefetch results on real traces are exploratory (Section 5.3) and are not used to judge H2.

### 13.9 Thresholds for H3 (unified score)

Mode B against Mode A, simulator, 5 seeds, primary settings chosen on the validation segments. Met on a workload if wasted bytes are lower in every seed, and at least one of hit ratio, byte hit ratio and AMAT is at least 2% better in relative terms while none is more than 1% worse in relative terms.
- ASSUMPTION: these thresholds reuse the 2% and 1% of 13.4 and have no separate source.

H3 is supported only if the rule is met on both W8 and W9. If it is met on one of them, the result is "mixed" and names which. On uniform-size, uniform-cost workloads Mode B is expected to equal Mode A; the check is reported.

### 13.10 Outcomes and failures

Every hypothesis ends in one of these outcomes: supported, not supported, mixed (H3 only), descriptive only (a test could not be run, 13.4), or not tested (component not built, P7). "Not supported" is a result and is reported (P2). It is not a failure of the project.

A failure is a problem with the experiment, and it stops work until explained: a golden-test mismatch; a simulator and system disagreement beyond the limit of Section 11; a primary policy helping on W2; a run that did not meet the conditions of Section 10 or 16; a crash. A failed run is reported as a failure and is never dropped.

## 14. Reporting rule

- Results are reported either way. Every cell of every run block in Section 15 appears in the results, whether the learned policy won, tied or lost.
- No trace, size or seed is left out except through Section 6.4 (listed), and a crash (reported).
- Baselines of Section 4 appear in every table with the same cells as the learned policies.
- Every table and plot says whether its numbers are simulator or system, which capacity mode, which ratio (object or byte), and whether the reduction is form A or B.
- Per-trace values are shown. A pooled number never replaces them.
- A claim uses the words "we propose and evaluate". "First", "novel", "outperforms the state of the art" and "optimal" are not used (P5, P6).
- An analysis that was not planned here may be reported only if labelled exploratory. It never replaces a planned result.
- A hypothesis whose component was not built is reported as "not tested" (P7).
- Numbers from papers are marked Author-reported and are not mixed into our own tables without that label.

## 15. Experiment blocks

All ten blocks of Appendix D are listed. The tier follows amendment A2. The system traces are called S below.
- ASSUMPTION: S is W1 (alpha 1.0), W4 and R1, which gives three prepared traces and includes one real trace (Section 11). System runs use the three sizes of Section 8 and at least 5 repetitions.

- **E1 Headroom.** Context for H1, no hypothesis tested. Tier 1. W1 to W9 and the accepted real traces, every baseline row run, six sizes, both capacity modes. Metrics: miss ratios and the gap to OPT or Belady-size (7.4).
- **E2 Learned eviction.** Tests H1. Tier 1. Pool of 13.4 and the W2 control. Variables: model (logistic regression, gradient boosted trees), label (L2 of Section 12.4 and the other labels of Phase 7), K in {8, 16, 32, 64}. Metrics: both miss ratios, forms A and B, the summaries of 7.3, the worst case.
- **E3 Cost.** Tests H4. Tier 1. System traces S. Variables: model, K in {8, 16, 32, 64}, and concurrency.
  - ASSUMPTION: the concurrency levels are 1, 4 and 16 client connections.
  - Metrics: microseconds per decision, CPU, resident memory, throughput loss.
- **E4 Guard.** Tests H5. Tier 1. System traces S. Faults, from blueprint Phase 9: a corrupted model file, artificially slow inference, a workload the model was never trained on, and kill and restart. Sample rate R in {1%, 5%, 10%} (the sizes in the blueprint's guard overhead item).
  - ASSUMPTION: guard margin in {1%, 2%, 5%}, window 50,000 requests (the blueprint's example), and N = 3 consecutive windows before switching.
  - Metrics: hit ratio over time, worst case with and without the guard.
- **E5 Prefetch.** Tests H2. Needs Phase 10 (Tier 2). W7, plus W9, W1 and W2 for waste. Variables: minimum confidence, maximum prefetches per request, fixed against adaptive control (adaptive recomputes every 100 prefetches, as in the blueprint).
  - ASSUMPTION: minimum confidence in {0.2, 0.5, 0.8}, cap per request in {1, 2, 4}, and the fraction of the cache that unused prefetched items may occupy fixed at 10%.
  - Metrics: accuracy, coverage, waste, p99.
- **E6 Unified score.** Tests H3. Needs Phase 11, optional (A3). W8 and W9, plus a uniform-size, uniform-cost workload (W1) for the equality check. Modes A, B and B' of blueprint Phase 11. The V-term ablation has four variants: probability only, probability x cost, probability / size, full V.
  - ASSUMPTION: margin in {0.5, 1, 2}.
  - Metrics: hit ratio, byte hit ratio, AMAT, waste.
- **E7 Distributed scaling.** Tests no hypothesis. Needs Phase 12. Nodes 1, 2, 3 and 5. Skew is the four alpha values of W1. Metrics: throughput, latency, hit ratio.
- **E8 Failure.** Tests no hypothesis. Needs Phase 13. One node killed mid-run, with no replication, replication, and replication plus singleflight. Metrics: detection time, hit-ratio dip, backend spike, recovery time (Appendix C).
- **E9 Generalization.** Supports H1 and H5, tests neither alone. Tier 1. Train on some families and test on a family that was held out, with no random split inside a family, since a random split of one family can leak and hide degradation (the caution in [S4-FIFO]).
  - ASSUMPTION: the families are Zipf (W1), loop (W3), scan (W4), shift (W5), burst (W6), key-value (R1) and block (R2 and R3), held out one at a time.
  - Metrics: degradation against the in-family E2 result and against the best heuristic, with and without the guard.
- **E10 Cross-node hints.** Tests no hypothesis. Optional, needs Phase 13. Hints on and off. Metrics: correct-guess rate, hit ratio, extra messages.

## 16. Golden test and evidence rules

- The golden test (amendment A4) runs the same short trace through the simulator and the server, with one shard, no TTL, object-count capacity, no sampling and no randomness, and compares the sequence of hit or miss outcomes and the evicted keys. Agreement must be exact (Section 11.1). LFU ties are broken by evicting the least recently used among the items with minimum frequency.
- A performance number counts only if the builder ran the command and pasted the output ([RAN-USER]), system runs have at least 5 repetitions, and results/ENVIRONMENT.md is current (A6). A number that was not run is marked [NOT-RUN] and is never put in a results table.
- Every experiment records the commit, the command, the seeds, the date and the environment, and saves the raw output files.
- Same hardware and same settings across compared runs. Warm-up is excluded (Section 9).

## 17. Deviation procedure

- A DEVIATION is any change to this file, or any departure from it, after the tag protocol-v1.
- Each one is logged in docs/decision-log.md with the next free ID before it takes effect: what changed, why, the date from Get-Date, whether any result affected by it had already been seen, and which results it touches.
- A change made after results were seen is labelled "post hoc", and the affected results are re-run or labelled.
- The tag protocol-v1 is never moved or deleted. The log, and not the tag, records what changed. The final results state which deviations apply to them.
- A bug fix that does not change a threshold, a set, a size or a definition is not a deviation, but it is logged as a decision.

## 18. Freeze

- The tag protocol-v1 is created at the CHECKPOINT of Unit 1, after VERIFY, and not before.
- Before tagging: no placeholder text, every ASSUMPTION is kept in the text where it is used, and the three A5 items are present (a: Section 6, b: Section 11, c: Section 12).
- Before tagging: each of the hypotheses H1 to H5 has a test block and a way to be disproved, and each of E1 to E10 is listed in Section 15 with its hypothesis and tier.
- The tag is pushed together with the tag phase-1.