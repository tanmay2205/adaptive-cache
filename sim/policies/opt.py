"""Belady's OPT (protocol 12.2): offline reference, object-count capacity on a
uniform-size view of the trace only (amendment A1a). Never a baseline to beat.

On eviction it removes the cached key whose next request is furthest in the
future; keys with no future request go first. Among those, the one with the
oldest last access goes first (D-056; any choice gives the same miss count).

next_use[t] = index of the next non-DELETE request for the key of request t,
or None. Computed in one backward pass. Victim choice uses a max-heap with lazy
deletion, so each operation is O(log n).
"""
from __future__ import annotations

import heapq

from sim.runner import Trace


def next_use(trace: Trace) -> list[int | None]:
    nxt: list[int | None] = [None] * len(trace)
    seen: dict[str, int] = {}
    for t in range(len(trace) - 1, -1, -1):
        if trace.ops[t] == "DELETE":
            continue
        k = trace.keys[t]
        nxt[t] = seen.get(k)
        seen[k] = t
    return nxt


class OPT:
    name = "OPT"

    def __init__(self, trace: Trace) -> None:
        self._n = len(trace)
        self._next = next_use(trace)
        self._prio: dict[str, int] = {}       # key -> current priority
        self._heap: list[tuple[int, str]] = []

    def _set(self, key: str, t: int) -> None:
        nx = self._next[t]
        # no future request: rank above every real index, older last access
        # ranks higher
        p = nx if nx is not None else 2 * self._n - t
        self._prio[key] = p
        heapq.heappush(self._heap, (-p, key))

    def on_hit(self, key: str, t: int) -> None:
        self._set(key, t)

    def on_insert(self, key: str, size: int, cost: float, t: int) -> None:
        self._set(key, t)

    def victim(self) -> str:
        while True:
            negp, key = self._heap[0]
            if self._prio.get(key) == -negp:
                return key
            heapq.heappop(self._heap)            # stale entry

    def on_evict(self, key: str) -> None:
        del self._prio[key]

    on_delete = on_evict
