"""Tests for the Unit 8A cost benchmark (sim/experiments/e2_cost.py)."""
import random

import numpy as np

from sim.experiments import e2_cost
from sim.runner import Trace


class _Model:
    def __init__(self):
        w = np.arange(12, dtype=float)

        def score(X, w=w, b=0.5):
            return X @ w + b
        self.scorer = score


def _trace(n=6000, keys=300, seed=1):
    rng = random.Random(seed)
    ks = tuple(f"k{int(rng.paretovariate(1.0)) % keys}" for _ in range(n))
    return Trace(ks, ("GET",) * n, (1,) * n, (1.0,) * n)


def test_model_bytes_counts_arrays_and_floats():
    assert e2_cost.model_bytes(_Model()) == 12 * 8 + 8


def test_measure_times_only_model_decisions(monkeypatch):
    monkeypatch.setattr(e2_cost, "M", 2000)
    r = e2_cost.measure(_trace(), cap=50, model=_Model(), K=8, window=100, a=3000, seed=1)
    assert r["decisions"] > 0
    assert r["score_us_median"] > 0 and r["evict_us_median"] >= r["score_us_median"]
    assert r["learned_req_per_s"] > 0 and r["s3fifo_req_per_s"] > 0
    assert 0 < r["feature_keys"] <= 300 and r["feature_bytes"] > 0
