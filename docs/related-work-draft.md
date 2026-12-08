# Related work (draft)

Status: DRAFT, increment 11 of Unit 1. Every [Tag] is a row in docs/REFERENCES.md. Numbers taken from papers are Author-reported. How this project differs from this work is written in the positioning section (increment 12) and is not part of this page.

## 1. Heuristic eviction and admission

Classic recency and frequency policies have been extended by self-tuning designs such as [ARC], by admission filters built on compact frequency estimates such as [TinyLFU], and by policies that use object size and cost such as [GDSF]. [LHD] ranks objects by their estimated hit density. The authors of [S3-FIFO] and [SIEVE] report that simple FIFO-based designs are competitive with, or better than, more complex policies on their traces (Author-reported). [S3-FIFO] uses small FIFO queues, and [SIEVE] is a very simple FIFO-based algorithm. Production systems are described in [CacheLib], and cache workloads at scale are analysed in [Twitter-OSDI20]. In this project these papers define the baseline family and the real-trace sources.

## 2. Learned eviction

[LRB] learns to approximate a relaxed form of Belady's rule for content delivery caches. [HALP] combines a heuristic with a learned model in a production content delivery network and reports a 9.1% average reduction in the P95 DRAM byte miss ratio at peak with 1.8% extra CPU per request (Author-reported). [GL-Cache] learns at the level of groups of objects, and [3L-Cache] is a learning-based policy aimed at lower overhead. In hardware, [Hawkeye] learns from Belady's decisions on past accesses and [Glider] applies deep learning to replacement. A concern that runs through this area is the cost of a model per decision and the risk that a learned policy is worse than a simple one on some traces; [S4-FIFO] raises this concern.

## 3. Learning at the level of the cache

[LeCaR] and [CACHEUS] use online learning to choose between or blend simple recency and frequency experts. [S4-FIFO] uses learning to configure a FIFO-based heuristic and aims at robustness and interpretability. It is the closest published design to the cache-level comparison arm of this project, which follows its spirit and is not a new design.

## 4. Prefetching and joint decisions

[Hashemi2018] learn memory access patterns with neural models for hardware prefetching. [DEAP-Cache] and [JointLearn2025] learn prefetching and eviction together, in hardware-style settings; [DEAP-Cache] is evaluated on very small caches. Any claim about joint decisions in this project must stay narrow because of these two papers.

## 5. Distributed caching

[Karger1997] introduced consistent hashing, which places keys on nodes so that few keys move when nodes join or leave. [CacheLib] and [Twitter-OSDI20] describe production caches at scale. Coverage of this theme in the sources held so far is thin, and it is flagged for follow-up before the final report.

## 6. Positioning

What we propose and evaluate. An open-source distributed in-memory cache written in Go, with a simulator, in which eviction can be learned (K sampled candidates scored by a model), prefetching is predictive and cost-aware, a guard returns to a baseline when the model does worse, and the added overhead is measured. The evaluation is pre-registered in docs/protocol.md. Its question is when learning helps and at what cost, not whether it helps.

Closest work and how this project relates to it:
- [S3-FIFO] is a baseline in our evaluation. We do not claim to beat it in general.
- [LRB] and [HALP] are learned eviction at production scale. Ours is the same kind of policy. We do not claim a new model or a new label. The label in Section 12.4 of the protocol adapts the relaxed-Belady idea of [LRB].
- [S4-FIFO] is the closest published design to our cache-level comparison arm. We re-implement it in spirit as a comparison, not as a contribution.
- [DEAP-Cache] and [JointLearn2025] already learn prefetching and eviction together in hardware-style settings. A joint value score for a software key-value cache is an option we evaluate (hypothesis H3), and it may not help.

What we may contribute, stated narrowly: one open and reproducible implementation that combines these parts in a distributed cache; a guard tested by fault injection (H5); measured overhead (H4); and a pre-registered test of when learning beats the best heuristic (H1). Each is a claim to be tested, and each may end as not supported.

What we do not claim: that any of these ideas is new in itself, or that our system is better than any published system. The search behind this page covered only the sources in docs/REFERENCES.md, so we do not claim that no other work does these things.