"""Per-key features for learned eviction (blueprint Phase 7, Unit 7).

Time is the index of a request in the trace (protocol 12.1). The features of
key o at time t use only requests with index < t, the ones a cache has
already seen when it must decide at t. FeatureState is fed the trace in order
(observe) and can be asked for any key's features at the current time
(features); it never sees a later request, so it cannot leak the future.
test_no_future_leakage replaces the whole future and checks nothing changes.

Count windows are in requests (simulator rule of blueprint Phase 7); the
window unit W is the L1 horizon H of the trace (decision D-102).

What counts as an access: GET and SET. A DELETE removes the object, so its
history is forgotten: after a DELETE the key looks never seen.
"""
from __future__ import annotations

from bisect import bisect_left
from dataclasses import dataclass

MISSING = -1.0  # value of a feature that has no history yet (documented per feature)


@dataclass(frozen=True)
class Spec:
    name: str
    definition: str
    available_because: str  # leakage audit: why it exists at decision time


FEATURE_SPEC: tuple[Spec, ...] = (
    Spec("since_last", "t minus the index of the key's latest access; MISSING if never accessed",
         "the latest access happened before t; the cache records it when it happens"),
    Spec("count_w1", "accesses of the key in requests [t - W, t)",
         "counts only requests before t"),
    Spec("count_w5", "accesses of the key in requests [t - 5W, t)",
         "counts only requests before t"),
    Spec("count_w15", "accesses of the key in requests [t - 15W, t)",
         "counts only requests before t"),
    Spec("gap1", "most recent gap between two accesses of the key (requests); MISSING if fewer than 2",
         "both accesses are before t"),
    Spec("gap2", "second most recent gap; MISSING if fewer than 3 accesses",
         "both accesses are before t"),
    Spec("gap3", "third most recent gap; MISSING if fewer than 4 accesses",
         "both accesses are before t"),
    Spec("gap_mean", "mean of gap1..gap3 that exist; MISSING if none",
         "average of features that are themselves from the past"),
    Spec("size", "size_bytes of the key's latest access; MISSING if never accessed",
         "the size is known once the object has been requested or stored"),
    Spec("age", "t minus the index of the key's first access since its last DELETE; MISSING if never",
         "the first access is before t"),
    Spec("miss_cost", "miss_cost_ms of the key's latest access; MISSING if never accessed",
         "the cost of the latest fetch is observed when that fetch happens (trace column in "
         "the simulator)"),
    Spec("last_prefetch", "1 if the key's latest access was a prefetch, else 0 (always 0 until "
         "prefetching exists, Unit 10)",
         "set by the cache when it issues the access"),
)
FEATURE_NAMES: tuple[str, ...] = tuple(s.name for s in FEATURE_SPEC)


class _Key:
    __slots__ = ("times", "head", "first", "size", "cost", "prefetch")

    def __init__(self, t: int):
        self.times: list[int] = []  # access indices, increasing; times[head:] are kept
        self.head = 0
        self.first = t
        self.size = 0
        self.cost = 0.0
        self.prefetch = 0


class FeatureState:
    """Streaming feature extractor. Call observe() for every request in order
    and features(key, t) with t = the index of the next request to observe."""

    def __init__(self, window: int):
        if window < 1:
            raise ValueError("window must be >= 1")
        self.W = window
        self.keep = 15 * window  # oldest window that is counted
        self.keys: dict[str, _Key] = {}
        self.t = 0  # index of the next request

    def observe(self, key: str, op: str, size: int, cost: float, t: int,
                prefetch: bool = False) -> None:
        if t != self.t:
            raise ValueError(f"requests must be observed in order: got {t}, expected {self.t}")
        self.t = t + 1
        if op == "DELETE":
            self.keys.pop(key, None)
            return
        k = self.keys.get(key)
        if k is None:
            k = self.keys[key] = _Key(t)
        k.times.append(t)
        k.size, k.cost, k.prefetch = size, cost, int(prefetch)
        # Trim accesses older than the largest window, but keep the last 4
        # (they give gap1..gap3) and amortise the list copy.
        if k.head > 64 and k.head > len(k.times) // 2:
            k.times = k.times[k.head:]
            k.head = 0
        limit = len(k.times) - 4
        while k.head < limit and k.times[k.head] < t - self.keep:
            k.head += 1

    def features(self, key: str, t: int) -> list[float]:
        """Features of key at time t, in FEATURE_NAMES order."""
        if t != self.t:
            raise ValueError(f"features are only defined at the current time {self.t}, got {t}")
        k = self.keys.get(key)
        if k is None:
            return [MISSING, 0, 0, 0, MISSING, MISSING, MISSING, MISSING, MISSING, MISSING,
                    MISSING, 0]
        ts = k.times
        last = ts[-1]
        counts = [len(ts) - max(k.head, bisect_left(ts, t - span, k.head))
                  for span in (self.W, 5 * self.W, self.keep)]
        gaps = [ts[-1 - i] - ts[-2 - i] for i in range(3) if len(ts) >= i + 2]
        g = gaps + [MISSING] * (3 - len(gaps))
        mean = sum(gaps) / len(gaps) if gaps else MISSING
        return [t - last, *counts, *g, mean, k.size, t - k.first, k.cost, k.prefetch]
