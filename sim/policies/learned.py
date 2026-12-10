"""Learned eviction policy for the simulator (blueprint Phase 8, Unit 8A).

On eviction it draws K cached objects uniformly at random, computes their
features (ml/features.py) and evicts the one with the lowest keep score
(the model's reuse probability, or minus its predicted log distance for L3).

Before `switch_at` (the end of the training segment, D-110) it runs the
fallback S3-FIFO (protocol B4): a model cannot exist before its training data
does. At switch_at it takes over the same cached set; S3-FIFO's state is
dropped.

No future information: the policy holds the trace only to feed FeatureState,
and request t-1 is observed at the start of request t, so a decision during
request t sees requests < t only (leakage test in
sim/tests/test_learned_policy.py).

scorer: a function from an (n, len(FEATURE_NAMES)) float array to n keep
scores (higher = keep).
"""
from __future__ import annotations

import random
from typing import Callable

import numpy as np

from ml.features import FeatureState
from sim.policies.modern import S3FIFO
from sim.runner import Trace


class Learned:
    def __init__(self, trace: Trace, capacity: int, scorer: Callable[[np.ndarray], np.ndarray],
                 K: int, seed: int, switch_at: int, window: int, name: str = "Learned"):
        self.name = name
        self._tr = trace
        self._score = scorer
        self._K = K
        self._rng = random.Random(seed)
        self._switch = switch_at
        self._fs = FeatureState(window)
        self._fallback: S3FIFO | None = S3FIFO(capacity) if switch_at > 0 else None
        self._items: list[str] = []
        self._pos: dict[str, int] = {}
        self._t = 0
        self.model_start: int | None = None   # request index of the first model decision
        self.decisions = 0

    def before_request(self, t: int) -> None:
        if t > 0:
            u = t - 1
            self._fs.observe(self._tr.keys[u], self._tr.ops[u], self._tr.sizes[u],
                             self._tr.costs[u], u)
        self._t = t
        if t >= self._switch:
            self._fallback = None

    def _add(self, key: str) -> None:
        self._pos[key] = len(self._items)
        self._items.append(key)

    def _remove(self, key: str) -> None:
        i = self._pos.pop(key)
        last = self._items.pop()
        if last != key:
            self._items[i] = last
            self._pos[last] = i

    def on_hit(self, key: str, t: int) -> None:
        if self._fallback is not None:
            self._fallback.on_hit(key, t)

    def on_insert(self, key: str, size: int, cost: float, t: int) -> None:
        self._add(key)
        if self._fallback is not None:
            self._fallback.on_insert(key, size, cost, t)

    def victim(self) -> str:
        if self._fallback is not None:
            return self._fallback.victim()
        cand = self._rng.sample(self._items, min(self._K, len(self._items)))
        X = np.array([self._fs.features(k, self._t) for k in cand], dtype=float)
        if self.model_start is None:
            self.model_start = self._t
        self.decisions += 1
        return cand[int(np.argmin(self._score(X)))]

    def on_evict(self, key: str) -> None:
        self._remove(key)
        if self._fallback is not None:
            self._fallback.on_evict(key)

    def on_delete(self, key: str) -> None:
        self._remove(key)
        if self._fallback is not None:
            self._fallback.on_delete(key)
