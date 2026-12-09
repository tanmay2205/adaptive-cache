# results/bench (Unit 5B micro-benchmarks)

Run on the owner's machine by Claude (A9 c); results/ENVIRONMENT.md refreshed 2026-12-09 16:58 just before.
Command (from cache/): `go test -run '^$' -bench BenchmarkStore -benchtime=1s -count=5 ./internal/store/`
Workload: see cache/internal/store/bench_test.go (Zipf 1.01 over 100,000 keys, 90% Get / 10% Set, read-through, capacity 10,000 items).

- 5b_before.txt: raw output, 5 repetitions per configuration, at the commit in 5b_before_commit.txt plus the uncommitted bench_test.go (same file as committed with it).
- prof_before/: mutex and CPU profiles of LRU, 64 shards, 64 goroutines (-benchtime=2s, -mutexprofilefraction 1); *_top.txt are `go tool pprof -top` summaries.
- 5b_after.txt: same command after the read-lock hit path (D-079), separate run 17:09. Not comparable alone with 5b_before.txt: LRU, whose code did not change, ran about 15% faster, i.e. machine drift.
- 5b_summary.csv: mean/min/max of 5b_before.txt and 5b_after.txt.
- 5b_ab_interleaved.txt: drift-controlled comparison, 17:11: test binaries built from commit 40d3f2a (before) and from the read-lock change (after), run alternately, 5 rounds each, `-test.benchtime=1s -test.count=1`. 5b_ab_summary.csv summarises it. LRU is the control (unchanged code): within noise. This is the comparison to quote.
- prof_after/: mutex and CPU profiles of SIEVE, 1 shard, 8 goroutines after the change.
