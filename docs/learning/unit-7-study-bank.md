# Unit 7 study bank

STUDY BANK (written by Claude, not the owner's answers). Check questions with model answers for revision. They are not a record of the owner's understanding and not an exam pass (A9 d). Background: decision log D-102 to D-107, docs/leakage-audit.md.

**Q1. Why does the telemetry logger drop events instead of waiting when its buffer is full?**
Telemetry exists to watch the cache, not to slow it. If Log waited for a slow disk, every request would wait too, and latency would depend on the logger. Dropping keeps the request path fast. Counting the drops keeps the data honest: you know how many events are missing. The test proves it: with a writer that never accepts a byte, 10,000 Log calls returned in about 3 ms (R-701).

**Q2. What is data leakage? Give one example that our tests would catch.**
Leakage is a model input that would not exist at the moment the decision is made, usually information from the future. Example: computing "accesses in the last window" from a window centred on t instead of ending at t. test_no_future_leakage replaces every request from t onward with random traffic and requires identical features, so any use of the future changes the features and fails the test.

**Q3. Why split by time and not at random?**
Requests close in time are related (the same hot keys, the same bursts). A random split puts requests from the same minute in both training and test, so the model is tested on a future it has partly seen. Splitting by time (train on the first 50%, validate on the next 20%, test on the last 30%) matches deployment: train on the past, run on the future.

**Q4. A training row's key is next requested early in the validation segment. What is its L1 label, and why?**
0 (no next use). Protocol 13.1 says no validation or test request may be used to compute a training label. So labels look only inside the row's own segment, and a next use in a later segment counts as none. The cost is a small bias near the end of each segment. The benefit is that the training labels cannot leak test information.

**Q5. Why must H, B and the sampling rate come from the training segment only?**
They are settings chosen from data. If they were measured on the whole trace, information from the test segment would shape the training data. The test test_training_side_does_not_depend_on_later_segments rewrites everything after the validation start and requires the same H, the same B and identical training rows.

**Q6. What is the relaxed-Belady label L2, and why is it "relaxed"?**
Belady-size would evict the object whose next request is farthest away (times its size). Learning that exact choice is hard. The relaxed rule says any object whose next request is beyond a boundary B is an acceptable victim. B is the smallest distance seen among Belady-size's evictions on the training segment. Label 1 means "needed soon" (d <= B); label 0 means acceptable to evict. It is never called the optimal label.

**Q7. Why is there no L2 boundary in 16 of 39 cells?**
Belady-size evicts objects with no future request first. If such an object is always in the cache (traces keep bringing one-time keys, and bigger caches hold more of them), then no recorded eviction ever has a future request. Protocol 12.4 records only those, so nothing is recorded and B does not exist. This is a property of the frozen rule, found before any model was trained, and it is reported rather than patched (D-104, D-107).

**Q8. Online and offline features matched exactly on W1 but `size` differed on R1. Is the pipeline broken?**
No. The real trace records different sizes for the same key (for example a SET of 109 bytes and later GETs of 108). On a hit the node serves the value it stored, so the online size is the stored size. The offline feature takes the trace row's size. All 68 requests with a size difference were GET hits serving a stored value, and the other 10 features matched exactly. The difference depends on the cache's state, so the offline code cannot reproduce it without simulating the node's cache. It is documented, not hidden (D-106).

**Q9. Why are dataset rows taken from a cache at eviction moments, not one row per request?**
The learned policy will be asked a specific question: at an eviction, which of K sampled cached objects should leave? Training rows should look like that question. A row per request would only describe keys at the moment they are requested (since_last equals the gap that just ended), which differs from the objects the policy must score. A reference LRU cache stands in for the cache until the learned policy exists (ASSUMPTION, D-105).

**Q10. What does dataset versioning record, and why?**
The manifest records:
- the feature names and definitions, and the window
- H and B and how many evictions gave B
- the split points
- the sampling cache, rate and seed
- a hash of the trace content and the code commit
- a version hash of all of the above

With it, a dataset can be rebuilt exactly, and a model can name exactly which data it was trained on (blueprint 3.4 model file "trained_on").
