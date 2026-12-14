"""Tests for the Unit 8A H1 report helpers (sim/analysis/e2_h1.py)."""
import pytest

from sim.analysis import e2_h1


def test_bootstrap_ci_is_fixed_and_brackets_constant_mean():
    assert e2_h1.bootstrap_ci([0.03] * 9) == pytest.approx((0.03, 0.03))
    v = [-0.2, -0.05, -0.02, -0.01, 0.0, 0.01, 0.02, 0.03, 0.04]
    lo, hi = e2_h1.bootstrap_ci(v)
    assert (lo, hi) == e2_h1.bootstrap_ci(v)          # fixed seed: same interval every run
    assert lo < sum(v) / len(v) < hi


def test_value_on_uses_given_reference_and_needs_every_size():
    W = e2_h1.W
    base = {("w", 0.1, W): {"FIFO": {"": 0.5}}, ("w", 0.4, W): {"FIFO": {"": 0.2}}}
    learned = {("w", 0.1, W): {"p": {"1": 0.4, "2": 0.6}}, ("w", 0.4, W): {"p": {"1": 0.1}}}
    caps = {("w", 0.1): 1000, ("w", 0.4): 4000}
    fifo = lambda c: c["FIFO"][""]
    # 0.1: seed mean 0.5 -> 0; 0.4: (0.2 - 0.1) / 0.2 = 0.5; mean 0.25
    assert e2_h1.value_on(base, learned, caps, "w", "p", (0.1, 0.4), fifo) == 0.25
    del learned[("w", 0.4, W)]
    assert e2_h1.value_on(base, learned, caps, "w", "p", (0.1, 0.4), fifo) is None
    caps[("w", 0.1)] = 50                              # below the floor of 6.4
    assert e2_h1.value_on(base, learned, caps, "w", "p", (0.1,), fifo) is None
