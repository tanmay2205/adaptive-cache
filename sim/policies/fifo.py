"""FIFO: evict the key that was inserted earliest. A hit changes nothing."""
from __future__ import annotations

from collections import OrderedDict


class FIFO:
    name = "FIFO"

    def __init__(self) -> None:
        self._q: OrderedDict[str, None] = OrderedDict()   # oldest first

    def on_hit(self, key: str, t: int) -> None:
        pass

    def on_insert(self, key: str, size: int, cost: float, t: int) -> None:
        self._q[key] = None

    def victim(self) -> str:
        return next(iter(self._q))

    def on_evict(self, key: str) -> None:
        del self._q[key]

    def on_delete(self, key: str) -> None:
        del self._q[key]
