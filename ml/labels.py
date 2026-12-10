"""Labels for learned eviction (blueprint Phase 7; protocol 12.4 and 13.1).

A row asks about object o at decision time t (o is cached, o's latest access
was at index a < t). d = next(o, t) - t is the distance in requests to o's
next request, looked up INSIDE THE SEGMENT the row belongs to (protocol 13.1:
no request of another segment may be used to compute a label). A next use
outside the segment counts as no next use in it.

L1 (D-103): 1 if d <= H, else 0. H = horizon(training keys, capacity).
L2 relaxed-Belady label (protocol 12.4; never "optimal label"): 1 ("needed
    soon") if d <= B, else 0 (an acceptable victim). B = l2_boundary(training
    segment, capacity). No B -> no L2 label (None).
L3 (D-103): ln(1 + min(d, L)), L = number of requests in the segment; no next
    use -> ln(1 + L).
H and B come from the training segment only (protocol 12.4, 13.1).
"""
from __future__ import annotations

import math
import statistics
from typing import Sequence

from sim.policies.belady_size import BeladySize
from sim.policies.opt import next_use
from sim.runner import Trace, run


def horizon(keys: Sequence[str], capacity: int) -> int:
    """H for L1 (blueprint Phase 7: the number of requests in which about as
    many distinct keys appear as the cache holds). The keys are cut into
    consecutive windows, each closed when it has seen `capacity` distinct
    keys; H is the median window length (ASSUMPTION D-103). If no window
    closes, H is the number of requests."""
    lengths, seen, start = [], set(), 0
    for i, k in enumerate(keys):
        seen.add(k)
        if len(seen) >= capacity:
            lengths.append(i + 1 - start)
            seen, start = set(), i + 1
    if not lengths:
        return len(keys)
    return int(statistics.median_low(lengths))


def l2_boundary(train: Trace, capacity: int, warm_start: int,
                mode: str = "objects") -> tuple[int | None, int]:
    """Protocol 12.4 steps 1-3: run Belady-size on the training segment at the
    target capacity; for each eviction at index >= warm_start whose victim has
    a future request (inside the segment), record d = next(victim, t) - t.
    Returns (B = smallest d or None, number of recorded evictions)."""
    nxt = next_use(train)
    rec: list = []
    run(train, BeladySize(train), capacity, mode=mode, warmup=0, record=rec)
    last: dict[str, int] = {}
    best, count = None, 0
    ri = 0
    for t in range(len(train)):
        # evictions recorded at request t happen before t updates `last`
        while ri < len(rec) and rec[ri][0] == t:
            for v in rec[ri][2]:
                nx = nxt[last[v]]
                if t >= warm_start and nx is not None:
                    d = nx - t
                    count += 1
                    best = d if best is None or d < best else best
            ri += 1
        if train.ops[t] != "DELETE":
            last[train.keys[t]] = t
    return best, count


class Labeler:
    """Labels for rows of one segment (a Trace holding only that segment)."""

    def __init__(self, segment: Trace, H: int, B: int | None):
        self.next = next_use(segment)
        self.H, self.B, self.L = H, B, len(segment)

    def labels(self, last_access: int, t: int) -> tuple[int, int | None, float]:
        """(L1, L2, L3) for an object whose latest access before t was at
        index last_access (both indices inside the segment)."""
        nx = self.next[last_access]
        if nx is not None and nx < t:
            raise ValueError("last_access is not the latest access before t")
        d = None if nx is None else nx - t
        l1 = int(d is not None and d <= self.H)
        l2 = None if self.B is None else int(d is not None and d <= self.B)
        l3 = math.log(1 + (self.L if d is None else min(d, self.L)))
        return l1, l2, l3
