# cache/

Go module: the cache engine, the node server and the load generator.

Status (Unit 5B, 2026-12-09): `internal/policy` has FIFO, LRU, LFU, SIEVE and S3-FIFO; `internal/store` is the sharded store with item/byte capacity, TTL with sweeper and key sampling. The golden test matches the simulator exactly; benchmarks and the bottleneck analysis are in results/bench and docs/bottleneck-5b.md. The server and load generator come in Unit 6.

Run the tests with the race detector (Windows: `C:\msys64\ucrt64\bin` must be on PATH, D-071):

    go test -race ./...
