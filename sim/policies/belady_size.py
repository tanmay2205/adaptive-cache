"""Belady-size (protocol 12.3): an offline reference, NOT an upper bound
(amendment A1b). Built in Unit 7 for the L2 boundary of protocol 12.4 (D-102).

On eviction it removes the cached object with the largest (next(o, t) - t) x
size, where t is the current request. Objects with no future request go
first, largest size first, then the least recently used. Ties between
objects with a future request (equal score) go to the larger size, then the
older last access (ASSUMPTION; the protocol does not order them).

"size" is the size the runner passes: 1 for every object in object-count mode
(runner convention, D-054), so there the ranking is OPT's (test
test_object_mode_equals_opt); size_bytes in byte mode.

Why size groups: (next - t) x size changes order as t moves when sizes
differ, so one fixed heap cannot hold the order. Within one size the order
is fixed (by next), so each size keeps a max-heap by next, and an eviction
compares the tops of all size groups in one numpy step.
"""
from __future__ import annotations

import heapq

import numpy as np

from sim.policies.opt import next_use
from sim.runner import Trace


class BeladySize:
    name = "Belady-size"

    def __init__(self, trace: Trace) -> None:
        self._next = next_use(trace)
        self._t = 0
        # key -> (size, next or None, last access) for every cached object
        self._info: dict[str, tuple[int, int | None, int]] = {}
        # objects with no future: heap of (-size, last access, key)
        self._nofuture: list[tuple[int, int, str]] = []
        # per size group g: heap of (-next, last access, key)
        self._group: dict[int, int] = {}       # size -> group index
        self._heaps: list[list[tuple[int, int, str]]] = []
        self._sizes = np.zeros(0)              # size of group g
        self._top = np.zeros(0)                # next of group g's top, -inf if empty
        self._dirty: set[int] = set()

    def before_request(self, t: int) -> None:
        self._t = t

    def _valid(self, key: str, nx: int | None, last: int) -> bool:
        info = self._info.get(key)
        return info is not None and info[1] == nx and info[2] == last

    def _add(self, key: str, size: int, t: int) -> None:
        nx = self._next[t]
        self._info[key] = (size, nx, t)
        if nx is None:
            heapq.heappush(self._nofuture, (-size, t, key))
            return
        g = self._group.get(size)
        if g is None:
            g = self._group[size] = len(self._heaps)
            self._heaps.append([])
            self._sizes = np.append(self._sizes, float(size))
            self._top = np.append(self._top, -np.inf)
        heapq.heappush(self._heaps[g], (-nx, t, key))
        if nx > self._top[g]:
            self._top[g] = nx

    def on_insert(self, key: str, size: int, cost: float, t: int) -> None:
        self._add(key, size, t)

    def on_hit(self, key: str, t: int) -> None:
        size, nx, _ = self._info[key]
        if nx is not None:
            self._dirty.add(self._group[size])  # old entry may be its group's top
        self._add(key, size, t)

    def _clean(self, g: int) -> None:
        h = self._heaps[g]
        while h and not self._valid(h[0][2], -h[0][0], h[0][1]):
            heapq.heappop(h)
        self._top[g] = -h[0][0] if h else -np.inf

    def victim(self) -> str:
        h = self._nofuture
        while h:
            negsize, last, key = h[0]
            if self._valid(key, None, last):
                return key
            heapq.heappop(h)
        for g in self._dirty:
            self._clean(g)
        self._dirty.clear()
        live = np.isfinite(self._top)  # empty groups out (also avoids 0 x -inf for size 0)
        score = np.where(live, self._sizes * (self._top - self._t), -np.inf)
        best = score.max()
        # ties: larger size, then (within a group, by heap order) older access
        g = int(np.flatnonzero(score == best)[np.argmax(self._sizes[score == best])])
        return self._heaps[g][0][2]

    def on_evict(self, key: str) -> None:
        size, nx, _ = self._info.pop(key)
        if nx is not None:
            self._dirty.add(self._group[size])

    on_delete = on_evict
