# results/bench (Unit 5B micro-benchmarks)

Run on the owner's machine by Claude (A9 c); results/ENVIRONMENT.md refreshed 2026-12-09 16:58 just before.
Command (from cache/): `go test -run '^$' -bench BenchmarkStore -benchtime=1s -count=5 ./internal/store/`
Workload: see cache/internal/store/bench_test.go (Zipf 1.01 over 100,000 keys, 90% Get / 10% Set, read-through, capacity 10,000 items).

- 5b_before.txt: raw output, 5 repetitions per configuration, at the commit in 5b_before_commit.txt plus the uncommitted bench_test.go (same file as committed with it).
- prof_before/: mutex and CPU profiles of LRU, 64 shards, 64 goroutines (-benchtime=2s, -mutexprofilefraction 1); *_top.txt are `go tool pprof -top` summaries.
