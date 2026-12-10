"""Tests for ml/labels.py (Unit 7): L1, L2 (relaxed-Belady, protocol 12.4), L3."""
import math

from ml.labels import Labeler, horizon, l2_boundary
from sim.runner import Trace


def T(keys, sizes=None):
    n = len(keys)
    return Trace(tuple(keys), ("GET",) * n, tuple(sizes or [1] * n), (1.0,) * n)


def test_horizon_is_median_window_to_reach_capacity_distinct_keys():
    # capacity 2: windows end when 2 distinct keys are seen:
    # [A A B] len 3, [C C C D] len 4, [E F] len 2 -> median 3
    keys = list("AAB") + list("CCCD") + list("EF") + ["G"]
    assert horizon(keys, 2) == 3


def test_horizon_when_capacity_never_reached():
    assert horizon(list("AAAA"), 5) == 4


def test_l2_boundary_is_smallest_eviction_distance_after_warmup():
    # cap 2 (objects; Belady-size = OPT here). Next uses: A0->4, B1->6, C2->5, rest none.
    # t2 C: evict B (next 6 beats A's 4), d = 6 - 2 = 4
    # t3 D: evict C (next 5 beats A's 4), d = 5 - 3 = 2
    # t5, t6: victims have no future request -> not recorded
    tr = T(["A", "B", "C", "D", "A", "C", "B"])
    b, n = l2_boundary(tr, 2, warm_start=0)
    assert (b, n) == (2, 2)
    b, n = l2_boundary(tr, 2, warm_start=3)   # only evictions at t >= 3 recorded
    assert (b, n) == (2, 1)
    assert l2_boundary(tr, 10, warm_start=0) == (None, 0)  # never evicts


def test_labels_use_only_the_segment():
    # segment: A at 0 and 3; B at 1 only (its next use is outside the segment)
    seg = T(["A", "B", "x", "A", "y"])
    lab = Labeler(seg, H=2, B=1)
    # A last accessed at 0, asked at t=2: next at 3, d = 1
    assert lab.labels(0, 2) == (1, 1, math.log(2))
    # A asked at t=1 would be d = 2: L1 yes (<= H 2), L2 no (> B 1)
    assert lab.labels(0, 1) == (1, 0, math.log(3))
    # B: no future inside the segment -> L1 0, L2 0, L3 = ln(1 + segment length)
    assert lab.labels(1, 2) == (0, 0, math.log(1 + 5))


def test_no_l2_without_boundary():
    lab = Labeler(T(["A", "A"]), H=1, B=None)
    l1, l2, l3 = lab.labels(0, 1)
    assert l2 is None
