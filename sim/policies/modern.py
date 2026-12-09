"""Modern baselines (interface: sim/runner.py).

SIEVE follows Algorithm 1 of [SIEVE] (NSDI '24, Section 3.1).
"""
from __future__ import annotations


class SIEVE:
    """One FIFO queue, one visited bit per key and a moving hand.

    The queue runs from the tail (oldest insert) to the head (newest insert).
    A hit sets the visited bit and moves nothing. A new key goes to the head
    with visited = 0. To evict, the hand starts where it stopped last time (the
    tail if it is unset) and moves towards the head: a visited key has its bit
    cleared and stays where it is; the first unvisited key is the victim. The
    hand is then left on the victim's neighbour towards the head; if there is
    none it is unset, so the next search starts again at the tail
    (Algorithm 1, lines 5-14).
    """
    name = "SIEVE"

    def __init__(self) -> None:
        self._vis: dict[str, bool] = {}
        self._to_head: dict[str, str | None] = {}   # "prev" in the paper
        self._to_tail: dict[str, str | None] = {}
        self._head: str | None = None
        self._tail: str | None = None
        self._hand: str | None = None

    def on_hit(self, key: str, t: int) -> None:
        self._vis[key] = True                       # line 2

    def on_insert(self, key: str, size: int, cost: float, t: int) -> None:
        self._vis[key] = False                      # lines 15-16
        self._to_head[key] = None
        self._to_tail[key] = self._head
        if self._head is not None:
            self._to_head[self._head] = key
        self._head = key
        if self._tail is None:
            self._tail = key

    def victim(self) -> str:
        o = self._hand if self._hand is not None else self._tail   # 5-7
        while self._vis[o]:                                         # 8
            self._vis[o] = False                                    # 9
            o = self._to_head[o]                                    # 10
            if o is None:                                           # 11-12
                o = self._tail
        self._hand = self._to_head[o]                               # 13
        return o

    def on_evict(self, key: str) -> None:
        # A removed key that holds the hand passes it on towards the head (as
        # in line 13); this matters only for DELETE, which the paper does not
        # cover (D-060).
        if self._hand == key:
            self._hand = self._to_head[key]
        h, tl = self._to_head.pop(key), self._to_tail.pop(key)
        del self._vis[key]
        if h is None:
            self._head = tl
        else:
            self._to_tail[h] = tl
        if tl is None:
            self._tail = h
        else:
            self._to_head[tl] = h

    on_delete = on_evict
