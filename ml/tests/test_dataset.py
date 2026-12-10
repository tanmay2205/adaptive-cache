"""Tests for ml/dataset.py (Unit 7): time split, leakage, versioning."""
import math
import random

import pytest

from ml.dataset import SEGMENTS, build, split_points
from ml.features import FEATURE_NAMES
from sim.policies.opt import next_use
from sim.runner import Trace


def rand_trace(seed, n=6000, nkeys=300):
    rng = random.Random(seed)
    keys = [f"k{int(rng.paretovariate(0.9)) % nkeys}" for _ in range(n)]
    ops = ["DELETE" if rng.random() < 0.01 else ("SET" if rng.random() < 0.1 else "GET") for _ in range(n)]
    return Trace(tuple(keys), tuple(ops), tuple(rng.randint(1, 50) for _ in range(n)),
                 tuple(rng.random() for _ in range(n)))


def test_split_points_50_20_30():
    assert split_points(1000) == (500, 700)
    assert split_points(7) == (3, 4)


@pytest.mark.parametrize("seed", range(3))
def test_time_split_no_training_row_after_any_test_row(seed):
    rows, man = build(rand_trace(seed), capacity=30, seed=seed)
    by = {s: [r["t"] for r in rows if r["segment"] == s] for s in SEGMENTS}
    assert all(by[s] for s in SEGMENTS), "every segment has rows"
    assert max(by["train"]) < min(by["val"]) and max(by["val"]) < min(by["test"])
    assert max(by["train"]) < min(by["test"])           # the blueprint's test
    a, b = man["split"]["val_start"], man["split"]["test_start"]
    assert max(by["train"]) < a <= min(by["val"]) and max(by["val"]) < b <= min(by["test"])
    assert min(by["train"]) >= man["split"]["warm_start"]


@pytest.mark.parametrize("seed", range(3))
def test_training_side_does_not_depend_on_later_segments(seed):
    """Leakage test: rewrite every request from the validation start on;
    H, B and every training row (features and labels) must not change."""
    tr = rand_trace(seed)
    a, _ = split_points(len(tr))
    rng = random.Random(99)
    n = len(tr) - a
    other = Trace(tr.keys[:a] + tuple(f"z{rng.randint(0, 50)}" for _ in range(n)),
                  tr.ops[:a] + ("GET",) * n, tr.sizes[:a] + (7,) * n, tr.costs[:a] + (0.5,) * n)
    r1, m1 = build(tr, capacity=30, seed=seed)
    r2, m2 = build(other, capacity=30, seed=seed)
    assert m1["labels"]["H"] == m2["labels"]["H"] and m1["labels"]["B"] == m2["labels"]["B"]
    t1 = [r for r in r1 if r["segment"] == "train"]
    t2 = [r for r in r2 if r["segment"] == "train"]
    assert t1 == t2 and t1


def test_labels_are_inside_the_segment():
    tr = rand_trace(5)
    rows, man = build(tr, capacity=30, seed=5)
    H, B = man["labels"]["H"], man["labels"]["B"]
    bounds = {"train": (0, man["split"]["val_start"]),
              "val": (man["split"]["val_start"], man["split"]["test_start"]),
              "test": (man["split"]["test_start"], len(tr))}
    for r in rows[::7]:
        lo, hi = bounds[r["segment"]]
        nxt = next((j for j in range(r["t"], hi) if tr.keys[j] == r["key"] and tr.ops[j] != "DELETE"), None)
        d = None if nxt is None else nxt - r["t"]
        assert r["l1"] == int(d is not None and d <= H)
        assert r["l2"] == (None if B is None else int(d is not None and d <= B))
        assert r["l3"] == pytest.approx(math.log(1 + ((hi - lo) if d is None else min(d, hi - lo))))


def test_rows_are_cached_objects_with_past_features():
    rows, _ = build(rand_trace(6), capacity=30, seed=6)
    for r in rows[:200]:
        assert set(FEATURE_NAMES) <= set(r)
        assert r["since_last"] >= 1          # sampled objects are cached, accessed before t


def test_reproducible_and_manifest():
    tr = rand_trace(8)
    r1, m1 = build(tr, capacity=30, seed=1)
    r2, m2 = build(tr, capacity=30, seed=1)
    assert r1 == r2 and m1 == m2
    r3, m3 = build(tr, capacity=30, seed=2)
    assert m3["version"] != m1["version"]
    for k in ("version", "features", "labels", "split", "sampling", "rows"):
        assert k in m1
    assert m1["features"]["names"] == list(FEATURE_NAMES)
    assert sum(m1["rows"][s]["count"] for s in SEGMENTS) == len(r1)
