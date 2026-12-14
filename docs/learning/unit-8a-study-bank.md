# Unit 8A study bank

STUDY BANK (written by Claude, not the owner's answers). Check questions with model answers for revision. They are not a record of the owner's understanding and not an exam pass (A9 d). Background: decision log D-110 to D-115, docs/checkpoints/phase-8a.md, results/unit8a/h1_report.md.

**Q1. How does the learned policy choose a victim, and why sample K objects instead of scoring the whole cache?**
On each eviction it picks K cached keys at random, computes their 12 features from the past only, asks the model for a keep score, and evicts the lowest. Scoring every cached object would cost time proportional to the cache size on every eviction (thousands of model calls). Sampling makes the cost proportional to K, a small constant. The price is that the true worst object is often not in the sample, so the policy is approximate even with a perfect model.

**Q2. What is logistic regression, and why standardise the features and take ln(1 + x) first?**
Logistic regression computes a weighted sum of the features and passes it through the sigmoid, 1 / (1 + e^-z), to get a probability between 0 and 1. Our features (counts, gaps, ages) are very skewed: a gap can be 1 or 1,000,000. The log squashes that range so one huge value does not dominate. Standardising (subtract the mean, divide by the standard deviation, using training rows only) puts all inputs on one scale, so the weights are comparable and the solver converges. We folded the scaling into the weights, so scoring is one dot product: about 11 µs for 16 rows in Python (R-807).

**Q3. What is a gradient boosted tree model, and why cap the depth at 3?**
It is a sum of small decision trees. Each new tree is fitted to the errors left by the trees before it. Shallow trees with few leaves keep the model small and fast: g20 has 20 trees of depth at most 3, 11 KB of parameters. LightGBM grows trees leaf by leaf, and with 15 leaves it reached depth 11, which is slow to evaluate and can overfit. Capping the depth bounds the work per score: every tree takes at most 3 comparisons.

**Q4. Our models had a test AUC of about 0.80, yet they lost to S3-FIFO. How can a good predictor give a worse cache?**
This is objective mismatch. AUC asks whether the model ranks "reused soon" above "not reused soon" across all rows. The cache needs something narrower: among K sampled objects, find the one whose next use is farthest away. A model can rank well on average and still make costly mistakes on exactly the objects that matter. S3-FIFO also has a structural advantage: it removes one-hit objects quickly through its small queue, which a sampled policy only finds by chance. That is why the blueprint says to judge by miss ratio, not by accuracy.

**Q5. Explain the result on W4_scan at 40% (LR lost 114.6%; test AUC 0.019).**
An AUC near 0 means the ranking is almost exactly reversed: the model keeps what it should evict. Training AUC was 0.995 and validation 0.250, so the pattern changed after the training segment. A scan trace has phases, and a feature that meant "hot" in the training phase means "about to be abandoned" later. This is distribution shift. The reading is exploratory, but it shows why a learned policy needs a guard (Phase 9): a fallback that takes over when the model is wrong.

**Q6. What is calibration, and why do our primary models have none?**
A model is calibrated if, among the cases where it says 0.7, about 70% really happen. We measure it with the Brier score (mean squared error of the probability) and ECE (the average gap between predicted and observed rates over probability bins). Our primaries use label L3, a regression of ln(1 + distance), which outputs a distance, not a probability. So calibration does not apply to them; their AUC is computed against L1 to compare ranking quality.

**Q7. What does feature importance (gain) tell us, and what did it show?**
Gain importance adds up how much each feature's splits reduced the training loss. Here the three access counts gave 69% of the gain, and age 11.6%. size and miss_cost gave almost nothing, as expected with object-count capacity and no cost-aware objective. Caveat: gain shows what the model used, not what causes reuse, and correlated features share the credit.

**Q8. Why was the H1 answer negative, and why is that an honest result and not a failure?**
Under the frozen rules (13.4 and 13.5), a policy needs a mean of at least +2% over the best heuristic, a significant one-sided Wilcoxon test after Holm correction, and a tail no worse than -1%, or a per-trace win in every seed. Both primaries averaged about -5% and met none of these. The rules were fixed before the results (P1, P3), so we cannot move the bar afterwards. Protocol 13.10 says "not supported" is a result. A project that reports it with its evidence is more credible than one that tunes until something wins.

**Q9. Why compare against the best heuristic of each cell, not against LRU?**
It is the strongest fair competitor: in each trace and size, the best of seven heuristics. Beating LRU is easy (our models beat FIFO by about 15% on average). The useful question is whether learning beats what an engineer could get by picking the right heuristic. Even the best single fixed heuristic over the pool, W-TinyLFU, scores -3.9% against the per-cell best. So that bar is high.

**Q10. What is the cache-level arm, and what did it show?**
Instead of scoring objects, a small decision tree adjusts one setting of S3-FIFO (the small-queue share) every 20,000 requests, using window statistics. It is cheap: one decision per window, not per eviction. It stayed within 1% of the best heuristic on most traces but lost on W3 (-19.5%) and W5 (-4.2%), where the window statistics misled the tree. It is a comparison arm, not part of H1.

**Q11. Why did larger K make results worse?**
This is an exploratory reading. With K = 8 the sample often contains an obviously cold object, and the model only needs to spot it. With K = 64 the choice depends on finer differences between many candidates, where the model's errors matter more. It is also four times more scoring work. So "more candidates" is not automatically better when the scorer is imperfect.

**Q12. The simulator ran 91-97% slower with the learned policy. Does that settle H4?**
No. These are Python simulator timings, mostly the cost of updating the feature state on every request. H4 is judged on the Go system in Unit 8B: at most 100 µs per decision and at most 5% throughput loss (13.6). The simulator numbers are still warnings: the p99 decision time was already above 100 µs, and the feature state keeps every key ever seen, so the Go version needs a bounded store.
