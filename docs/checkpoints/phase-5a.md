# CHECKPOINT: Unit 5A (Go engine part A), blueprint Phase 5 first half (A7)
Date: 2026-12-09
Checkpoint commit: the commit that adds this file; tag phase-5a on it.
Approval: owner in chat 2026-12-09, "skip the quiz, start Unit 5A" (D-070).

## Implementation summary
1. `cache/internal/policy`: the Policy interface of blueprint 3.3, FIFO and LRU on one O(1) queue (D-072).
2. `cache/internal/store`: sharded map (default 64 shards, FNV-1a), one RWMutex, map, capacity share and policy per shard; item or byte capacity; O(k) key sampling with a key slice and an index map (D-073).
3. TTL: lazy expiry on Get, a sampled background sweeper, Close (D-074).
4. Tests: hand traces equal to the simulator, capacity split, byte mode, invariants after random operations, sampling, TTL with a fake clock, the real sweeper, and concurrency under `-race`.
5. Concepts note `docs/learning/unit-5a-concepts.md` (D-027 debt) and study bank `docs/learning/unit-5a-study-bank.md` (Claude-written).

## Commands executed and actual results [RAN-CC]
- `go vet ./...`: no findings; `gofmt -l internal`: no files.
- `go test -race -count=1 -v ./...` (with C:\msys64\ucrt64\bin on PATH, D-071): 27 tests pass, 0 fail (docs/evidence/unit5a/inc4_go_test_race.txt).
- `go test -race -count=5 ./...`: all packages ok (inc4_go_test_race_x5.txt).
- The race detector found one race during the work. It was in the test code: checkInvariants read shard internals while the sweeper ran. The fix was in the test (stop the sweeper first, take the read locks). The store code did not change.

## EXIT CRITERIA TABLE (workflow protocol, Unit 5A)
| # | Criterion | Status | Evidence |
|---|---|---|---|
| 1 | Unit tests: operations, expiry, eviction order, concurrency | PASS | 27 tests, inc4_go_test_race.txt |
| 2 | `go test -race` clean | PASS | inc4_go_test_race_x5.txt (5 repeats) |
| 3 | No lock held across slow calls | PASS (by inspection) | The store makes no I/O or backend calls. Under a shard lock it only touches the map, the key slice and the policy. The sweeper holds one shard's lock at a time, for at most SweepSample keys. [READ-ONLY] |
| 4 | Scope: store, byte/item capacity, lazy TTL + sweeper, Policy, FIFO + LRU, key slice + index map | PASS | cache/internal/store, cache/internal/policy |

## Record (workflow protocol asks for these)
- **Why shard:** one lock would queue every request behind every other. With N shards, requests for keys in different shards run in parallel.
- **Why per-shard policy:** each shard's policy is touched only under that shard's lock, so there is no global lock. The cost is that eviction is local: a full shard evicts while another shard may have room, so the cache as a whole is not exact LRU. With 1 shard it is exact, which is how the golden test (Unit 5B) runs. The hit-ratio effect is to be measured, not assumed.
- **How sampling works:** every shard keeps its keys in a slice, plus a map from key to slice position. Delete swaps the last key into the hole (O(1)). Sampling k keys runs k steps of Fisher-Yates on the front of the slice, giving k distinct keys in O(k).

## Verdict
UNIT PASSED. Owner understanding is not tested by this verdict; the study bank is Claude-written and is not an exam (A9 d). Check questions of Units 1 and 4 remain DEBT (D-044, D-070).

## Unresolved problems
1. Throughput, scaling and contention are not measured; that is Unit 5B (benchmarks run on the owner's machine, A6).
2. The sweep sample (20) and the one-sample-per-tick rule have no source (ASSUMPTION, D-074).
3. In byte mode a size change on Set is remove + insert; the simulator ignores size changes (D-073).
4. Len/Used include expired items not yet removed.
5. Carried: Unit 2 real traces; DEBT D-043/D-044/D-070; byte capacity and Belady-size in Phase 14 (D-069).
