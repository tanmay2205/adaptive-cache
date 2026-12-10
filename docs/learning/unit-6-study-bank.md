# Unit 6 study bank

STUDY BANK (written by Claude, not the owner's answers). Check questions with model answers for revision. They are not a record of the owner's understanding and not an exam pass (A9 d). Background: decision log D-082 to D-089. Q1-Q8 written during the runs; Q9-Q12 added with the results (D-093, D-095); Q13-Q16 added after the review and reruns (D-096 to D-100).

**Q1. What is coordinated omission, and how does the open-loop mode avoid it?**
A closed-loop client sends a request, waits for the answer, then sends the next. If the server stalls for 300 ms, the client sends nothing during the stall, so only one request looks slow, although real users arriving in those 300 ms would all have waited. The client has "coordinated" with the server and omitted the bad samples. The open-loop mode starts requests on a fixed schedule whatever happens, and measures latency from the scheduled start time, so the queue behind a stall is counted. Test result [RAN-CC]: one 300 ms stall in 2,000 requests gave closed-loop p95 0.43 ms and open-loop p95 228.9 ms (D-086, D-087).

**Q2. Why does the agreement test use replay mode, not open loop?**
The simulator processes requests strictly in order. Hit/miss depends on order, so the server must see the same order to be comparable. Replay sends each request after the previous one finished, from one client. Speed does not matter for this test; only hit ratio is compared.

**Q3. What is a cache stampede, and what does singleflight do?**
When a popular key misses (or expires), many clients ask for it at once; without protection every one of them calls the slow backend. Singleflight lets the first caller do the backend call and makes the others wait for its result. Test: 50 concurrent GETs of one missing key gave 1 backend call with singleflight and 50 without (D-085).

**Q4. Why can the server hit ratio differ from the simulator at all, if the policies match exactly (golden test)?**
The server uses 16 shards: each shard evicts among its own keys, not among all keys, so eviction is not global. Capacity is split across shards, and keys hash unevenly. The protocol allows 0.5 percentage points for this (protocol 11.2). A smoke test on a tiny 3,000-request trace showed differences up to 10 points at 1% size: there capacity was only a few items per shard, so sharding dominates. This is why the real test uses traces with at least 100,000 objects.

**Q5. Why was a new clock needed on Windows?**
Go's time.Now on this machine advances in steps of about 0.33-0.5 ms, so a 50 microsecond request usually measured 0 (199,971 of 200,000 short gaps read zero). QueryPerformanceCounter has a 200 ns step here. Whole-run timings of a second or more (Unit 5B benchmarks) are not affected (D-087).

**Q6. Why must the open-loop worker pool be large?**
Little's law: requests in flight = arrival rate x time each takes. At 2,000 requests/s and a worst backend delay of about 0.11 s, about 220 requests can be in flight; with fewer workers, requests would wait for a worker and the client itself would add queueing. 512 workers leave headroom (D-089).

**Q7. Why is one HdrHistogram kept per worker?**
The library's histogram is not safe for concurrent writes. Each worker records into its own and they are merged at the end, which is exact (bucket counts add) and needs no lock on the hot path.

**Q8. What is the main weakness of the latency numbers?**
Load generator, node and backend share one 16-thread laptop, so they compete for CPU, and the backend delay is simulated by sleeping. Numbers show differences between policies on this setup, not production latency. Runs are repeated 5 times and reported as median with min and max to show the spread.

**Q9. The agreement test passed for 43 of 45 cells. Why do you still call two cells failing, when you know the cause?**
The protocol fixed the rule (0.5 pp against the unsharded simulator) before the results. Changing the rule after seeing a failure would be moving the goalposts. So the cells are reported as failing, and the explanation is reported next to them with evidence: a 16-shard simulation gives the server's LFU numbers to four decimals (D-090, D-091).

**Q10. Why is LFU, and only LFU, sensitive to sharding on R1?**
In one LFU cache, keys with high counts take almost all the space, and new keys compete for the few slots at count 1, where they are evicted before a second hit. With 16 shards there are 16 such low-count groups, so more new keys survive to be hit again. FIFO, LRU, SIEVE and S3-FIFO do not lock old popular keys in like this, so splitting barely changes them. On the synthetic traces LFU was within 0.02 pp, so the effect depends on the real trace's mix of old popular and new keys.

**Q11. Why are p95 and p99 almost the same for all four policies?**
About a third of keys cost 100 ms on a miss. With hit ratios of 0.2-0.6, far more than 5% of requests are misses on those keys, so p95 and p99 fall inside the 100 ms +-10% band whatever the policy (spread between policies at most 0.9 ms in median p95). A better policy shows in p50 and in the hit ratio, not in these tails. To separate policies by tail latency you would need hit ratios high enough that slow misses fall below 5% or 1% of requests.

**Q12. On R1 the server's hit ratio in the latency runs was 20-23 points below the simulator (second run; first run 21-28). Is the server broken?**
No. In those runs misses take 5-100 ms and requests arrive at 2,000 per second. R1 repeats keys within milliseconds, so while the first miss is waiting for the backend, more GETs of the same key arrive; singleflight sends them one backend call but they are still misses. The simulator fills the cache instantly. A simulation with fills delayed by each key's backend delay gives 0.336 for LRU on R1, the same as the server (0.336 in the second run), and changes W1 and W4 by at most 0.02 points. The in-order agreement test uses a 0 ms backend, so it does not have this effect (D-095).

**Q13. The first open-loop run showed p50 about 0.65 ms on W1, the second about 0.16 ms. The cache did not change. What did, and why does it matter?**
The client did. It waited for each send time with time.Sleep, which on this Windows machine wakes up to about 0.5 ms late, and latency is counted from the scheduled time, so every request carried that oversleep (about 0.35 ms). The fix sleeps until 2 ms before the send time and then spins on the precise clock. A measuring tool must be checked against a case with a known answer: here, an all-hit trace in closed loop (about 0.08 ms) showed that the open-loop client added its own delay. About 0.05 ms of client overhead remains and is stated as a limitation (D-096, D-097).

**Q14. What was the read-through overwrite race, and why did fixing it change R1 LFU's hit ratio by 8 points?**
A GET miss asks the backend and stores the answer when it returns. If a PUT for the same key landed in between, the late store wrote the old value over the new one (a correctness bug). The fix marks an in-flight fetch "dirty" when a PUT or DELETE arrives, and a dirty fetch does not store. The hit-ratio effect came from a side effect: storing over an existing key counts as an access for the policy, so in the old node each SET during a fetch gave the key an extra access. For LFU that raises the count and keeps the key in the cache longer, crowding out others. A 2x2 run (old/new node x old/new client) showed the node change was the cause; the mechanism is from reading the code (D-098).

**Q15. Why was the cpu_pct column of the first two runs not used?**
It is the Go runtime's own estimate (CPU available minus time the scheduler counted as idle). With the new evenly paced client it read about 70%, with the old bursty client about 3%, while Windows' own count of the node's CPU time was 23-37% in all four cases. A number that moves 20x when the server's work did not change is not measuring the server. The node now reports the OS count instead (D-099); the old estimate is kept only for comparison. A new test showed the estimate did not move at all during 200 ms of busy work.

**Q16. With the OS count, node CPU ranged 18-67% of one core. Can you say which policy uses the least CPU?**
No. Within a single cell the five repetitions differ by up to 42 points (W1 S3-FIFO 17.8-59.8%), which is more than the differences between policies' medians. There is no trend over repetition order, so it is not warm-up or drift that we can see. When the noise between repetitions is larger than the difference between options, the honest statement is "no difference shown", and the number is reported as a range. To compare policies' CPU you would need a quieter setup (load generator on another machine, or many more repetitions) (D-100).
