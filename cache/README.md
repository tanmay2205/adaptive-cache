# cache/

Go module: the cache engine, the node server and the load generator.

Status (Unit 5A, 2026-12-09): `internal/policy` (Policy interface, FIFO, LRU) and `internal/store` (sharded store, item/byte capacity, TTL with sweeper, key sampling) are built and tested. The server, the other policies and the benchmarks come in later units.

Run the tests with the race detector (Windows: `C:\msys64\ucrt64\bin` must be on PATH, D-071):

    go test -race ./...
