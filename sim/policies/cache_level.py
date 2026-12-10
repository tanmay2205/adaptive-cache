"""Cache-level learned arm (blueprint Phase 8, Unit 8A): a small model picks
S3-FIFO's small-queue share from cache-level statistics, every WINDOW requests.
It is a comparison arm, not a subject of H1 (protocol 3).

Design (fixed before any result, D-113):
- Choices for the small-queue share: CHOICES (S3-FIFO's own default is 0.10).
- Window statistics, computed from the requests of one window only (past
  only when used online): share of unique keys, share of one-hit keys among
  them, share of keys also seen in the previous window, and capacity divided
  by the window's unique keys.
- Training (training segment only): replay S3-FIFO with each choice over the
  training segment and count misses per window; the target for the statistics
  of window i is the choice with the fewest misses in window i+1 (ties: the
  choice nearest 0.10, then the smaller). Model: a depth-3 decision tree.
- Online: S3-FIFO with 0.10 until switch_at (end of the training segment,
  as the learned policy, D-110); after that, at each window boundary the tree
  reads the last full window's statistics and sets the share for the next one.
"""
from __future__ import annotations

from collections import Counter

import numpy as np
from sklearn.tree import DecisionTreeClassifier

from sim.policies.modern import S3FIFO
from sim.runner import Trace, run

CHOICES = (0.01, 0.05, 0.10, 0.20, 0.40)
DEFAULT = 0.10
WINDOW = 20_000
STAT_NAMES = ("unique_share", "one_hit_share", "overlap_prev", "cap_over_unique")


class S3FIFOTunable(S3FIFO):
    """S3-FIFO whose small-queue share can change while it runs. With share
    0.10 and no change it is S3-FIFO exactly (test)."""

    def __init__(self, capacity: int, small_frac: float = DEFAULT) -> None:
        super().__init__(capacity)
        self._cap = capacity
        self.set_small_frac(small_frac)

    def set_small_frac(self, f: float) -> None:
        self.small_frac = f
        self._s_cap = int(self._cap * f)
        self._m_cap = self._cap - self._s_cap


def window_stats(keys, prev_keys: set, capacity: int) -> list[float]:
    c = Counter(keys)
    u = len(c)
    if u == 0:
        return [0.0, 0.0, 0.0, 0.0]
    return [u / len(keys), sum(1 for v in c.values() if v == 1) / u,
            sum(1 for k in c if k in prev_keys) / u, capacity / u]


def all_window_stats(keys, capacity: int, end: int) -> np.ndarray:
    """Statistics of every full window [i*W, (i+1)*W) with (i+1)*W <= end."""
    out, prev = [], set()
    for lo in range(0, end - WINDOW + 1, WINDOW):
        w = keys[lo:lo + WINDOW]
        out.append(window_stats(w, prev, capacity))
        prev = set(w)
    return np.array(out, dtype=float)


def training_data(trace: Trace, capacity: int, end: int) -> tuple[np.ndarray, np.ndarray]:
    """(window statistics, target share) pairs from trace[:end] (the training segment)."""
    seg = Trace(trace.keys[:end], trace.ops[:end], trace.sizes[:end], trace.costs[:end])
    nwin = end // WINDOW
    misses = np.zeros((len(CHOICES), nwin))
    for j, f in enumerate(CHOICES):
        rec: list = []
        run(seg, S3FIFOTunable(capacity, f), capacity, warmup=0, record=rec)
        for t, hit, _ in rec:
            if t // WINDOW < nwin and not hit:
                misses[j, t // WINDOW] += 1
    order = sorted(range(len(CHOICES)), key=lambda j: (abs(CHOICES[j] - DEFAULT), CHOICES[j]))
    best = [min(order, key=lambda j: misses[j, i]) for i in range(1, nwin)]   # first minimum wins
    X = all_window_stats(seg.keys, capacity, end)[:nwin - 1]
    y = np.array([round(CHOICES[j] * 100) for j in best])
    return X, y


def fit(X: np.ndarray, y: np.ndarray, seed: int) -> DecisionTreeClassifier:
    return DecisionTreeClassifier(max_depth=3, random_state=seed).fit(X, y)


def train(trace: Trace, capacity: int, end: int, seed: int) -> DecisionTreeClassifier:
    return fit(*training_data(trace, capacity, end), seed)


class CacheLevel(S3FIFOTunable):
    def __init__(self, trace: Trace, capacity: int, model, switch_at: int,
                 name: str = "CacheLevel-S3FIFO") -> None:
        super().__init__(capacity, DEFAULT)
        self.name = name
        self._keys = trace.keys
        self._model = model
        self._switch = switch_at
        self._prev: set = set()
        self.history: list[tuple[int, float]] = []      # (t, share) after each change point

    def before_request(self, t: int) -> None:
        if t == 0 or t % WINDOW:
            return
        w = self._keys[t - WINDOW:t]                     # the last full window: requests < t
        stats = window_stats(w, self._prev, self._cap)
        self._prev = set(w)
        if t >= self._switch and self._model is not None:
            f = int(self._model.predict(np.array([stats]))[0]) / 100
            self.set_small_frac(f)
            self.history.append((t, f))
