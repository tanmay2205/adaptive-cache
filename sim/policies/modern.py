"""Modern baselines (interface: sim/runner.py).

SIEVE follows Algorithm 1 of [SIEVE] (NSDI '24, Section 3.1).
S3-FIFO follows the authors' libCacheSim code S3FIFOv0.c (D-062).
W-TinyLFU follows [TinyLFU] Sections 3-4 (D-063, D-064).
"""
from __future__ import annotations

import hashlib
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


def _pow2_at_least(n: int) -> int:
    p = 1
    while p < n:
        p *= 2
    return p


class TinyLFUSketch:
    """Frequency estimate of [TinyLFU] Section 3 (D-063, D-064).

    Count-min sketch: 4 rows, width = smallest power of two >= items, 4-bit
    counters (stop at 15). In front of it a doorkeeper Bloom filter sized for W
    keys at about 1% false positives (bits = power of two >= 9.6 W, 7 hashes).
    add(key): a key not in the doorkeeper is only put there; otherwise its 4
    counters are raised by 1. Every add counts towards the sample; after W
    adds all counters and the sample count are halved (integer division) and
    the doorkeeper is cleared (Sections 3.3 and 3.4.2). W = 10 x items, the
    Caffeine setting reported in Section 5. estimate(key) = the smallest of
    its 4 counters, plus 1 if the key is in the doorkeeper. Hashes come from
    blake2b with a fixed key, so runs are deterministic (protocol Section 9).
    """
    ROWS, CAP, DK_HASHES = 4, 15, 7

    def __init__(self, items: int, sample_factor: int = 10) -> None:
        items = max(1, items)
        self.width = _pow2_at_least(items)
        self.sample = sample_factor * items
        self.dk_bits = _pow2_at_least(int(9.6 * self.sample) + 1)
        self._rows = [bytearray(self.width) for _ in range(self.ROWS)]
        self._dk = bytearray(self.dk_bits // 8)
        self._count = 0
        self._memo: dict[str, tuple[list[int], list[int]]] = {}

    def _slots(self, key: str) -> tuple[list[int], list[int]]:
        s = self._memo.get(key)
        if s is None:
            d = hashlib.blake2b(key.encode(), digest_size=16,
                                key=b"adaptive-cache-seed0").digest()
            a, b, c, e = (int.from_bytes(d[i:i + 4], "little")
                          for i in (0, 4, 8, 12))
            b, e = b | 1, e | 1
            s = ([(a + i * b) & (self.width - 1) for i in range(self.ROWS)],
                 [(c + j * e) & (self.dk_bits - 1)
                  for j in range(self.DK_HASHES)])
            self._memo[key] = s
        return s

    def _in_dk(self, bits: list[int]) -> bool:
        return all(self._dk[x >> 3] >> (x & 7) & 1 for x in bits)

    def add(self, key: str) -> None:
        cms, dk = self._slots(key)
        if not self._in_dk(dk):
            for x in dk:
                self._dk[x >> 3] |= 1 << (x & 7)
        else:
            for row, x in zip(self._rows, cms):
                if row[x] < self.CAP:
                    row[x] += 1
        self._count += 1
        if self._count >= self.sample:
            for row in self._rows:
                for i, v in enumerate(row):
                    if v:
                        row[i] = v >> 1
            self._dk = bytearray(len(self._dk))
            self._count //= 2

    def estimate(self, key: str) -> int:
        cms, dk = self._slots(key)
        return (min(row[x] for row, x in zip(self._rows, cms))
                + (1 if self._in_dk(dk) else 0))


class WTinyLFU:
    """W-TinyLFU of [TinyLFU] Section 4 (D-063, D-064).

    Window: LRU holding max(1, int(0.01 C)). Main: SLRU holding the rest, with
    the protected part limited to int(0.8 x main) and new keys entering the
    probation part. Every request is recorded in the sketch. A new key always
    enters the window; when the window is over its share its LRU key moves to
    main if main has room. When the cache is full and the window is at (or
    over) its share, the window's LRU key (candidate) competes with main's
    victim (probation LRU, else protected LRU): the candidate stays only if
    its estimate is strictly higher; the loser is evicted. Otherwise main's
    victim is evicted. Hits: window -> window MRU; probation -> protected MRU
    (protected overflow goes back to probation MRU); protected -> MRU.
    """
    name = "W-TinyLFU"

    def __init__(self, capacity: int, sketch=None,
                 sketch_items: int | None = None) -> None:
        self._w_cap = max(1, int(capacity * 0.01))
        self._m_cap = capacity - self._w_cap
        self._p_cap = int(self._m_cap * 0.8)
        self._win: OrderedDict[str, int] = OrderedDict()    # LRU first
        self._prob: OrderedDict[str, int] = OrderedDict()
        self._prot: OrderedDict[str, int] = OrderedDict()
        self._w_used = self._prob_used = self._prot_used = 0
        self.sketch = sketch or TinyLFUSketch(sketch_items or capacity)

    def on_hit(self, key: str, t: int) -> None:
        self.sketch.add(key)
        if key in self._win:
            self._win.move_to_end(key)
        elif key in self._prot:
            self._prot.move_to_end(key)
        else:
            size = self._prob.pop(key)
            self._prob_used -= size
            self._prot[key] = size
            self._prot_used += size
            while self._prot_used > self._p_cap and len(self._prot) > 1:
                k, s = self._prot.popitem(last=False)
                self._prot_used -= s
                self._prob[k] = s
                self._prob_used += s

    def on_insert(self, key: str, size: int, cost: float, t: int) -> None:
        self.sketch.add(key)
        self._win[key] = size
        self._w_used += size
        while self._w_used > self._w_cap and len(self._win) > 1:
            k, s = next(iter(self._win.items()))
            if self._prob_used + self._prot_used + s > self._m_cap:
                break
            del self._win[k]
            self._w_used -= s
            self._prob[k] = s
            self._prob_used += s

    def _main_victim(self) -> str | None:
        if self._prob:
            return next(iter(self._prob))
        if self._prot:
            return next(iter(self._prot))
        return None

    def victim(self) -> str:
        v = self._main_victim()
        if self._win and (self._w_used >= self._w_cap or v is None):
            c = next(iter(self._win))
            if v is None or self.sketch.estimate(c) <= self.sketch.estimate(v):
                return c
        return v

    def on_evict(self, key: str) -> None:
        if key in self._win:
            self._w_used -= self._win.pop(key)
        elif key in self._prob:
            self._prob_used -= self._prob.pop(key)
        else:
            self._prot_used -= self._prot.pop(key)

    on_delete = on_evict
