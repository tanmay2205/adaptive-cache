"""Trace-driven cache simulator (blueprint Phase 3, Unit 3).

run(trace, policy, capacity) replays requests through one cache and returns
counts after warm-up. The runner owns what is in the cache; the policy only
decides who leaves (blueprint 3.3, Python method names):

    on_hit(key, t)                 a cached key was requested
    on_insert(key, size, cost, t)  a missed key was admitted
    victim() -> key                which cached key should leave next
    on_evict(key)                  the runner removed that key
    on_delete(key)                 a DELETE removed a cached key
    name                           short policy name
    before_request(t)              OPTIONAL: called first for every request t
                                   (Belady-size needs the current time, D-103)

Conventions (decision-log D-054):
- t is the request index in the trace (protocol 12.1).
- Warm-up: requests with index < floor(warmup * N) run normally but are not
  counted (protocol 9). Default warmup 0.10.
- GET and SET are both accesses: hit if cached, otherwise a miss and the key is
  admitted. DELETE removes the key and is not counted. (ASSUMPTION: synthetic
  workloads are GET-only, so this matters only for real traces.)
- Capacity mode "objects": every object has size 1, capacity = object count.
  Mode "bytes": size_bytes is used; an object larger than the whole cache is
  not admitted and counts as a miss (protocol 12.3 rule, used for all policies).
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Sequence

from sim.workloads.trace_format import iter_rows


@dataclass(frozen=True)
class Trace:
    keys: tuple[str, ...]
    ops: tuple[str, ...]
    sizes: tuple[int, ...]
    costs: tuple[float, ...]

    def __len__(self) -> int:
        return len(self.keys)


def make_trace(keys: Sequence[str], sizes: Sequence[int] | None = None,
               ops: Sequence[str] | None = None) -> Trace:
    """Build a small in-memory trace (used by tests)."""
    n = len(keys)
    return Trace(tuple(keys), tuple(ops or ["GET"] * n),
                 tuple(sizes or [1] * n), tuple([1.0] * n))


def load_trace(path: str) -> Trace:
    """Read a trace CSV (validated header) into memory."""
    keys, ops, sizes, costs = [], [], [], []
    with open(path, encoding="utf-8", newline="") as f:
        for _, fields in iter_rows(f):
            keys.append(fields[2])
            ops.append(fields[3])
            sizes.append(int(fields[4]))
            costs.append(float(fields[5]))
    return Trace(tuple(keys), tuple(ops), tuple(sizes), tuple(costs))


def footprint(trace: Trace, mode: str = "objects") -> int:
    """Unique objects (objects mode) or total bytes of unique objects, size
    taken at first request (protocol 8)."""
    first: dict[str, int] = {}
    for k, op, s in zip(trace.keys, trace.ops, trace.sizes):
        if op != "DELETE" and k not in first:
            first[k] = s
    return len(first) if mode == "objects" else sum(first.values())


def capacity_for(trace: Trace, frac: float, mode: str = "objects") -> int:
    """Capacity = ceil(frac * footprint) (protocol 8)."""
    return math.ceil(frac * footprint(trace, mode))


@dataclass
class Result:
    policy: str
    capacity: int
    mode: str
    requests: int = 0
    hits: int = 0
    bytes_requested: int = 0
    bytes_hit: int = 0
    evictions: int = 0

    @property
    def misses(self) -> int:
        return self.requests - self.hits

    @property
    def miss_ratio(self) -> float:
        return self.misses / self.requests if self.requests else float("nan")

    @property
    def byte_miss_ratio(self) -> float:
        if not self.bytes_requested:
            return float("nan")
        return (self.bytes_requested - self.bytes_hit) / self.bytes_requested


def run(trace: Trace, policy, capacity: int, mode: str = "objects",
        warmup: float = 0.10, record: list | None = None) -> Result:
    """Replay trace through policy. If record is a list, append (t, hit, evicted
    keys) for every counted request (used by the golden test later)."""
    if capacity < 1:
        raise ValueError("capacity must be >= 1")
    if mode not in ("objects", "bytes"):
        raise ValueError("mode must be 'objects' or 'bytes'")
    start = math.floor(warmup * len(trace))
    res = Result(policy.name, capacity, mode)
    cached: dict[str, int] = {}          # key -> size held
    used = 0
    tick = getattr(policy, "before_request", None)
    for t, (k, op, s, c) in enumerate(zip(trace.keys, trace.ops,
                                          trace.sizes, trace.costs)):
        if tick is not None:
            tick(t)
        size = 1 if mode == "objects" else s
        if op == "DELETE":
            if k in cached:
                used -= cached.pop(k)
                policy.on_delete(k)
            continue
        counted = t >= start
        evicted: list[str] = []
        if k in cached:
            hit = True
            policy.on_hit(k, t)
        else:
            hit = False
            if size <= capacity:
                while used + size > capacity:
                    v = policy.victim()
                    used -= cached.pop(v)
                    policy.on_evict(v)
                    evicted.append(v)
                cached[k] = size
                used += size
                policy.on_insert(k, size, c, t)
        if counted:
            res.requests += 1
            res.bytes_requested += size
            if hit:
                res.hits += 1
                res.bytes_hit += size
            res.evictions += len(evicted)
            if record is not None:
                record.append((t, hit, tuple(evicted)))
    return res
