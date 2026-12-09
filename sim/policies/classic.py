"""Classic policies: LRU, LFU and CLOCK (interface: sim/runner.py)."""
from __future__ import annotations

from collections import OrderedDict


class LRU:
    """Evict the key whose last access is oldest."""
    name = "LRU"

    def __init__(self) -> None:
        self._q: OrderedDict[str, None] = OrderedDict()   # least recent first

    def on_hit(self, key: str, t: int) -> None:
        self._q.move_to_end(key)

    def on_insert(self, key: str, size: int, cost: float, t: int) -> None:
        self._q[key] = None

    def victim(self) -> str:
        return next(iter(self._q))

    def on_evict(self, key: str) -> None:
        del self._q[key]

    on_delete = on_evict


class LFU:
    """Evict a key with the lowest access count; ties go to the least recently
    used among them (amendment A4). Counts are kept only while a key is cached
    and start at 1 on insert (D-055). O(1) per operation: one bucket per count."""
    name = "LFU"

    def __init__(self) -> None:
        self._freq: dict[str, int] = {}
        self._buckets: dict[int, OrderedDict[str, None]] = {}
        self._min = 0

    def _add(self, key: str, f: int) -> None:
        self._freq[key] = f
        self._buckets.setdefault(f, OrderedDict())[key] = None

    def _remove(self, key: str) -> int:
        f = self._freq.pop(key)
        b = self._buckets[f]
        del b[key]
        if not b:
            del self._buckets[f]
        return f

    def on_hit(self, key: str, t: int) -> None:
        f = self._remove(key)
        self._add(key, f + 1)
        if f == self._min and f not in self._buckets:
            self._min = f + 1

    def on_insert(self, key: str, size: int, cost: float, t: int) -> None:
        self._add(key, 1)
        self._min = 1

    def victim(self) -> str:
        if self._min not in self._buckets:      # after a delete emptied it
            self._min = min(self._buckets)
        return next(iter(self._buckets[self._min]))

    def on_evict(self, key: str) -> None:
        self._remove(key)

    on_delete = on_evict


class CLOCK:
    """Second chance. Keys sit on a circle in insertion order with one
    reference bit. A hit sets the bit. To evict, the hand moves from the oldest
    position: a key with bit 1 has it cleared and is passed; the first key with
    bit 0 is the victim. A new key gets bit 0 (D-055) and is placed just behind
    the hand, which is the tail of the queue used here."""
    name = "CLOCK"

    def __init__(self) -> None:
        self._q: OrderedDict[str, bool] = OrderedDict()   # hand at the front

    def on_hit(self, key: str, t: int) -> None:
        self._q[key] = True

    def on_insert(self, key: str, size: int, cost: float, t: int) -> None:
        self._q[key] = False

    def victim(self) -> str:
        while True:
            key, ref = next(iter(self._q.items()))
            if not ref:
                return key
            self._q[key] = False
            self._q.move_to_end(key)

    def on_evict(self, key: str) -> None:
        del self._q[key]

    on_delete = on_evict
