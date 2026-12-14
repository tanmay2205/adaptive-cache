# Unit 8B study bank

STUDY BANK (written by Claude, not the owner's answers). Check questions with model answers for revision. They are not a record of the owner's understanding and not an exam pass (A9 d). Background: decision log D-116 to D-119, docs/checkpoints/phase-8b.md, results/KEY_RESULTS.md R-810 to R-815.

**Q1. What is "exporting" a model, and why did we export to plain data plus a Go loop instead of calling Python or linking LightGBM?**
Exporting means writing the fitted model's numbers to a file: an LR model's weights and bias, or a tree model's split features, thresholds and leaf values. Another program can then compute the same score without the training library. Calling Python at runtime would add a second process and an IPC hop on every eviction. Linking LightGBM through cgo would make the node depend on a C library and complicate the builds. Our models are small: one dot product, or 20 trees of depth at most 3. So a plain Go loop is enough, takes about 0.13 µs per call, and is easy to check line by line (D-119). The price is that each new model type needs new Go code.

**Q2. How does a computer evaluate one decision tree from flat arrays?**
Each node has an index. The arrays hold, per node: which feature to test, the threshold, the left child, the right child, and the value if it is a leaf. Start at the root. If the node is a leaf, return its value. Otherwise compare row[feature] with the threshold, move to the left or right child, and repeat. A missing value (NaN) follows the node's stored default direction. The model's score is the sum over all trees, then negated if the file says so. Depth 3 means at most 3 comparisons per tree.

**Q3. Why does the equality test allow a tolerance (1e-9 relative) instead of demanding identical numbers, and why was our largest difference 1.78e-15?**
Floating-point addition is not associative: (a + b) + c can differ from a + (b + c) in the last bits. Python (numpy) and Go may add the same terms in a different order or use fused multiply-add, so tiny differences are normal and do not mean a bug. 1e-9 is far above rounding noise but far below anything that could change which key is evicted. 1.78e-15 is a few units in the last place of a double, which is what rounding alone produces. A real bug, such as a wrong feature order, gives differences of order 1, not 1e-15.

**Q4. Why must the Go loader refuse a model whose feature list differs from the code's?**
The model is just numbers attached to positions: weight 3 belongs to feature 3. If the file was trained with the features in a different order, or with one feature more, Go would still produce a number, but a wrong one, and the cache would silently evict badly. Refusing at load time turns a silent wrong answer into a loud startup error. This is the "Know" item of the unit.

**Q5. The simulator counts time in requests. How does the Go cache do the same with 16 independent shards?**
All shard policies share one atomic counter (D-116). Every hit or insert in any shard adds one, so the counter is the index of the request across the whole cache, as in the simulator. An atomic add is safe when many goroutines call it at once; the race detector run in Docker checked this (D-118). Under in-order replay, the counter equals the simulator's request index when the trace has no DELETE.

**Q6. Both the simulator and the Go policy pick random samples. How can we say they "agree"?**
We cannot ask for identical hits, because the random draws differ. We compare averages instead: the simulator's hit ratio averaged over seeds 1-5 against the node's averaged over 5 runs. The rule (protocol 11.2) is that the averages must be within 0.5 percentage points. All 18 cells passed, the largest gap being 0.021 pp. That is far smaller than the differences between policies, so the system is a faithful copy of the simulated policy.

**Q7. The learned eviction decision takes about 11 µs in Go and about 60 µs in Python. Why is Go faster, and why is the node's throughput loss only 2% when a request costs 3-5 times more in process?**
Go compiles to machine code and works on arrays without the interpreter overhead Python pays on every line. The node throughput includes much more than the policy: HTTP parsing, the loopback network and the load generator running on the same machine. In process, a request through the store costs about 1.5 µs with S3-FIFO and 5-7 µs with the learned policy. Through HTTP, the whole setup completes about 6,900 requests per second, one every 145 µs, so a few extra microseconds of policy work are a small share. With a faster front end the loss would be larger; that is why the H4 check is called preliminary.

**Q8. H4 passed its limits but H1 was negative. What is the honest summary of "learned eviction at what cost"?**
On these traces, the learned policy costs a little time (well inside the limits) and noticeably more memory (about 100-150 MB against 20-40 MB, because the feature state keeps every key). It gives a lower hit ratio than S3-FIFO. So today the cost buys nothing. The useful outcomes are the infrastructure (a checked export path, a faithful Go policy) and the measured overhead. A guard (Phase 9) is needed before anyone runs it in production.

**Q9. What is an optional interface in Go, and why did we use one for the value's byte length (D-117)?**
In Go, a type satisfies an interface just by having its methods. The store checks at runtime, `if bo, ok := pol.(ByteObserver); ok`, and calls ObserveBytes only on policies that have it. The learned model uses the object's byte size as a feature even when capacity counts objects, but the Policy interface did not carry the size in that mode. Adding a method to Policy would have forced changes in every existing policy and changed a planned interface. An optional extra interface adds the capability for the one policy that needs it and leaves the others untouched.
