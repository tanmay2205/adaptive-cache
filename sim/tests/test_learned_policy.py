"""Learned policy in the simulator (Unit 8A, sim/policies/learned.py)."""
import random

import numpy as np
import pytest

from ml.features import FEATURE_NAMES
from sim.policies.classic import LRU
from sim.policies.learned import Learned
from sim.policies.modern import S3FIFO
from sim.runner import Trace, run

SINCE = FEATURE_NAMES.index("since_last")


def keep_recent(X):
    """Keep score = -since_last: evicting the lowest keep score is LRU."""
    return -X[:, SINCE]


def rand_trace(seed, n=4000, nkeys=200, deletes=False):
    rng = random.Random(seed)
    keys = [f"k{int(rng.paretovariate(0.8)) % nkeys}" for _ in range(n)]
    ops = ["DELETE" if deletes and rng.random() < 0.02 else "GET" for _ in range(n)]
    return Trace(tuple(keys), tuple(ops), tuple(rng.randint(1, 9) for _ in range(n)), (1.0,) * n)


@pytest.mark.parametrize("seed", range(4))
def test_full_sample_with_recency_score_is_lru(seed):
    tr = rand_trace(seed)
    for cap in (5, 20, 60):
        lr = run(tr, Learned(tr, cap, keep_recent, K=10_000, seed=1, switch_at=0, window=50),
                 cap, warmup=0)
        base = run(tr, LRU(), cap, warmup=0)
        assert lr.hits == base.hits, (seed, cap)


def test_before_switch_it_is_s3fifo():
    tr = rand_trace(9)
    cap = 30
    a, b = [], []
    run(tr, Learned(tr, cap, keep_recent, K=8, seed=1, switch_at=len(tr), window=50), cap,
        warmup=0, record=a)
    run(tr, S3FIFO(cap), cap, warmup=0, record=b)
    assert a == b


@pytest.mark.parametrize("seed", range(3))
def test_decisions_do_not_depend_on_the_future(seed):
    """Leakage test: rewrite every request from t0 on; every eviction before
    t0 must be the same (same seed, same model)."""
    tr = rand_trace(seed, deletes=True)
    t0 = 2500
    rng = random.Random(42)
    other = Trace(tr.keys[:t0] + tuple(f"z{rng.randint(0, 30)}" for _ in range(len(tr) - t0)),
                  tr.ops, tr.sizes, tr.costs)

    def score(X):   # depends on several features, so a leak would show
        return -X[:, SINCE] + 3 * X[:, FEATURE_NAMES.index("count_w1")] + 0.1 * X[:, FEATURE_NAMES.index("gap_mean")]

    ra, rb = [], []
    run(tr, Learned(tr, 25, score, K=8, seed=seed, switch_at=1000, window=40), 25, warmup=0, record=ra)
    run(other, Learned(other, 25, score, K=8, seed=seed, switch_at=1000, window=40), 25, warmup=0, record=rb)
    assert [r for r in ra if r[0] < t0] == [r for r in rb if r[0] < t0]


def test_model_start_and_decision_count():
    tr = rand_trace(3)
    pol = Learned(tr, 20, keep_recent, K=4, seed=1, switch_at=1000, window=30)
    run(tr, pol, 20, warmup=0)
    assert pol.model_start is not None and pol.model_start >= 1000
    assert pol.decisions > 0


def test_scorer_sees_k_candidates_with_all_features():
    seen = []

    def score(X):
        seen.append(X.shape)
        return np.zeros(len(X))

    tr = rand_trace(4)
    run(tr, Learned(tr, 30, score, K=8, seed=1, switch_at=0, window=30), 30, warmup=0)
    assert seen and all(s == (8, len(FEATURE_NAMES)) for s in seen)
