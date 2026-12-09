"""Modern baselines (interface: sim/runner.py).

SIEVE follows Algorithm 1 of [SIEVE] (NSDI '24, Section 3.1).
S3-FIFO follows the authors' libCacheSim code S3FIFOv0.c (D-062).
"""
from __future__ import annotations

from collections import OrderedDict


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


class S3FIFO:
    """S3-FIFO as in the authors' own libCacheSim code, S3FIFOv0.c (labelled
    there as the implementation used in the [S3-FIFO] paper), chosen by the
    owner over a literal reading of Algorithm 1 (D-062).

    Small FIFO S holds int(0.1 * C), main FIFO M holds C - int(0.1 * C), and a
    ghost FIFO G of keys only holds int(0.9 * C) (all in objects or bytes, as
    the capacity mode). A hit adds 1 to the key's counter. A miss goes to M if
    the key is in G (and leaves G), otherwise to S, with counter 0. To evict:
    if M holds more than its share, or S is empty, evict from M, else from S.
      from S: the oldest key moves to M with counter 0 if its counter is >= 2;
              otherwise it is the victim and its key enters G. Repeat until a
              victim is found or S is empty (M may now exceed its share).
      from M: the oldest key with counter >= 1 is moved to the newest end
              with counter min(c, 3) - 1; the first key with counter 0 is the
              victim.
    G is trimmed lazily, in on_insert after the new key's own G entry is
    removed; with equal sizes this keeps exactly the same keys as trimming at
    every G insert (D-062).
    """
    name = "S3-FIFO"

    def __init__(self, capacity: int) -> None:
        self._s_cap = int(capacity * 0.10)
        self._m_cap = capacity - self._s_cap
        self._g_cap = int(capacity * 0.90)
        self._s: OrderedDict[str, int] = OrderedDict()   # oldest first
        self._m: OrderedDict[str, int] = OrderedDict()
        self._g: OrderedDict[str, int] = OrderedDict()
        self._s_used = self._m_used = self._g_used = 0
        self._freq: dict[str, int] = {}

    def on_hit(self, key: str, t: int) -> None:
        self._freq[key] += 1

    def on_insert(self, key: str, size: int, cost: float, t: int) -> None:
        if key in self._g:
            self._g_used -= self._g.pop(key)
            self._m[key] = size
            self._m_used += size
        else:
            self._s[key] = size
            self._s_used += size
        self._freq[key] = 0
        while self._g_used > self._g_cap:
            self._g_used -= self._g.popitem(last=False)[1]

    def victim(self) -> str:
        while True:
            if self._m_used > self._m_cap or self._s_used == 0:
                return self._victim_main()
            v = self._victim_small()
            if v is not None:
                return v

    def _victim_small(self) -> str | None:
        while self._s:
            key, size = next(iter(self._s.items()))
            if self._freq[key] >= 2:
                del self._s[key]
                self._s_used -= size
                self._m[key] = size
                self._m_used += size
                self._freq[key] = 0
            else:
                if size <= self._g_cap:
                    self._g[key] = size
                    self._g_used += size
                return key
        return None

    def _victim_main(self) -> str:
        while True:
            key = next(iter(self._m))
            f = self._freq[key]
            if f == 0:
                return key
            self._m.move_to_end(key)
            self._freq[key] = min(f, 3) - 1

    def on_evict(self, key: str) -> None:
        if key in self._s:
            self._s_used -= self._s.pop(key)
        else:
            self._m_used -= self._m.pop(key)
        del self._freq[key]

    on_delete = on_evict
