"""Tests for ml/features.py (Unit 7)."""
import random

import pytest

from ml.features import FEATURE_NAMES, FEATURE_SPEC, MISSING, FeatureState


def stream(reqs, W, query_at):
    """Feed reqs (key, op, size, cost) in order; return {t: features of key}
    for each (t, key) in query_at, taken just before request t is observed."""
    fs = FeatureState(W)
    want = {}
    for t, (k, op, size, cost) in enumerate(reqs):
        for qt, qk in query_at:
            if qt == t:
                want[(qt, qk)] = fs.features(qk, t)
        fs.observe(k, op, size, cost, t)
    for qt, qk in query_at:
        if qt == len(reqs):
            want[(qt, qk)] = fs.features(qk, qt)
    return want


def test_spec_lists_every_feature_with_a_reason():
    assert [s.name for s in FEATURE_SPEC] == list(FEATURE_NAMES)
    for s in FEATURE_SPEC:
        assert s.definition and s.available_because


def test_hand_example():
    # t: 0 A, 1 B, 2 A, 3 C, then features of A at t=4 (before request 4)
    reqs = [("A", "GET", 10, 1.0), ("B", "GET", 5, 2.0), ("A", "SET", 12, 3.0), ("C", "GET", 1, 1.0)]
    f = dict(zip(FEATURE_NAMES, stream(reqs, 2, [(4, "A")])[(4, "A")]))
    assert f["since_last"] == 2          # last access at 2
    assert f["count_w1"] == 1            # window [2, 4): access at 2
    assert f["count_w5"] == 2            # window [-6, 4): accesses at 0, 2
    assert f["count_w15"] == 2
    assert f["gap1"] == 2 and f["gap2"] == MISSING and f["gap3"] == MISSING
    assert f["gap_mean"] == 2
    assert f["size"] == 12               # size at the latest access
    assert f["age"] == 4                 # first seen at 0
    assert f["miss_cost"] == 3.0
    assert f["last_prefetch"] == 0


def test_unseen_key_has_missing_history():
    f = dict(zip(FEATURE_NAMES, FeatureState(10).features("never", 0)))
    assert f["since_last"] == MISSING and f["age"] == MISSING and f["count_w15"] == 0
    assert f["size"] == MISSING and f["gap_mean"] == MISSING


def test_delete_forgets_history():
    reqs = [("A", "GET", 1, 1.0), ("A", "GET", 1, 1.0), ("A", "DELETE", 0, 1.0), ("B", "GET", 1, 1.0)]
    f = dict(zip(FEATURE_NAMES, stream(reqs, 4, [(4, "A")])[(4, "A")]))
    assert f["since_last"] == MISSING and f["count_w1"] == 0


def test_three_gaps_most_recent_first():
    reqs = [("A", "GET", 1, 1.0)] + [("x", "GET", 1, 1.0)] * 3 + [("A", "GET", 1, 1.0)] \
        + [("x", "GET", 1, 1.0)] + [("A", "GET", 1, 1.0)] + [("A", "GET", 1, 1.0)]
    # A at 0, 4, 6, 7 -> gaps 4, 2, 1 (most recent first: 1, 2, 4)
    f = dict(zip(FEATURE_NAMES, stream(reqs, 100, [(8, "A")])[(8, "A")]))
    assert (f["gap1"], f["gap2"], f["gap3"]) == (1, 2, 4)
    assert f["gap_mean"] == pytest.approx(7 / 3)


@pytest.mark.parametrize("seed", range(5))
def test_no_future_leakage(seed):
    """Leakage test: features at time t must not change when every request
    from t onward is replaced by random traffic."""
    rng = random.Random(seed)
    keys = [f"k{i}" for i in range(30)]
    ops = ["GET"] * 8 + ["SET", "DELETE"]
    n = 2000
    base = [(rng.choice(keys), rng.choice(ops), rng.randint(1, 100), rng.random()) for _ in range(n)]
    for t in (1, 50, 999, 1500):
        other = base[:t] + [(rng.choice(keys), rng.choice(ops), rng.randint(1, 100), rng.random())
                            for _ in range(n - t)]
        q = [(t, k) for k in keys]
        assert stream(base, 37, q) == stream(other, 37, q)


def test_window_counts_match_brute_force():
    rng = random.Random(7)
    reqs = [(rng.choice("ABCDE"), "GET", 1, 1.0) for _ in range(3000)]
    W = 13
    fs = FeatureState(W)
    for t, (k, op, size, cost) in enumerate(reqs):
        if t % 97 == 0:
            for key in "ABCDE":
                f = dict(zip(FEATURE_NAMES, fs.features(key, t)))
                for name, span in (("count_w1", W), ("count_w5", 5 * W), ("count_w15", 15 * W)):
                    brute = sum(1 for j in range(max(0, t - span), t) if reqs[j][0] == key)
                    assert f[name] == brute, (t, key, name)
        fs.observe(k, op, size, cost, t)
