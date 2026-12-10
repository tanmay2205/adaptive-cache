"""e2_analysis: protocol 13.2-13.5 arithmetic on hand-made numbers."""
import math

import pytest

from sim.analysis.e2_analysis import (best_heuristic, form_a, form_b, helps_on_trace, holm,
                                      overall, per_trace, select)


def test_best_heuristic_alphabetical_tie():
    cell = {"LRU": {"": 0.4}, "FIFO": {"": 0.4}, "SIEVE": {"": 0.5}, "OPT": {"": 0.1}}
    assert best_heuristic(cell) == ("FIFO", 0.4)


def test_forms():
    assert form_a(0.5, 0.4) == pytest.approx(0.2)
    assert form_a(0.4, 0.8) == pytest.approx(-1.0)
    assert form_b(0.4, 0.8) == pytest.approx(-0.5)
    assert form_b(0.5, 0.4) == pytest.approx(0.2)
    assert math.isnan(form_a(0.0, 0.1))


def build(learned_mrs, sizes=(0.01, 0.1), cap=500):
    base, learned, caps = {}, {}, {}
    for f in sizes:
        base[("T", f, "val")] = {"FIFO": {"": 0.5}, "LRU": {"": 0.4}}
        learned[("T", f, "val")] = {"P": dict(learned_mrs[f])}
        caps[("T", f)] = cap
    return base, learned, caps


def test_per_trace_value_and_helps():
    seeds = {0.01: {1: 0.38, 2: 0.38, 3: 0.39, 4: 0.38, 5: 0.37},   # ~5% better than LRU
             0.1: {1: 0.39, 2: 0.39, 3: 0.39, 4: 0.39, 5: 0.39}}    # 2.5% better
    base, learned, caps = build(seeds)
    pt = per_trace(base, learned, caps, "T", "P", "val")
    assert pt["n_sizes"] == 2
    assert pt["value"] == pytest.approx(((0.4 - 0.38) / 0.4 + (0.4 - 0.39) / 0.4) / 2)
    assert helps_on_trace(pt)
    seeds[0.1][3] = 0.43                       # one seed bad -> that seed's value < 2%
    base, learned, caps = build(seeds)
    assert not helps_on_trace(per_trace(base, learned, caps, "T", "P", "val"))


def test_floor_excludes_small_caches():
    base, learned, caps = build({0.01: {1: 0.3}, 0.1: {1: 0.3}})
    caps[("T", 0.01)] = 99
    assert per_trace(base, learned, caps, "T", "P", "val")["n_sizes"] == 1


def test_overall_rules():
    vals = [0.05, 0.04, 0.03, 0.06, 0.02, 0.05, 0.01, 0.03, 0.04]
    o = overall(vals)
    assert o["mean"] == pytest.approx(sum(vals) / 9)
    assert o["p_raw"] == pytest.approx(1 / 512)          # all 9 positive, exact one-sided
    assert overall([0.1, 0, 0, 0, 0, 0.2, 0.3])["p_raw"] is None   # < 6 non-zero


def test_holm():
    adj = holm({"a": 0.01, "b": 0.04, "c": 0.03, "d": None})
    assert adj == {"a": pytest.approx(0.03), "c": pytest.approx(0.06), "b": pytest.approx(0.06)}


def test_select_prefers_higher_mean_then_list_order():
    base, learned, caps = build({0.01: {1: 0.3}, 0.1: {1: 0.3}})
    for k in learned:
        learned[k]["Q"] = dict(learned[k]["P"])
        learned[k]["R"] = {1: 0.45}
    best, ranking = select(base, learned, caps, ["Q", "P", "R"], pool=("T",))
    assert best == "Q" and ranking[-1][0] == "R"
