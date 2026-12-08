import numpy as np

from sim.workloads import generators as G
from sim.workloads.stats import (fit_zipf_alpha, reuse_distances,
                                 reuse_histogram, trace_stats)
from sim.workloads.trace_format import HEADER, write_lines


def test_reuse_distance_worked_example():
    # A B C B A : second B has distance 1 (C), second A has distance 2 (B, C)
    assert reuse_distances([0, 1, 2, 1, 0], 3) == [-1, -1, -1, 1, 2]
    # A A : immediate repeat has distance 0
    assert reuse_distances([0, 0], 1) == [-1, 0]


def test_reuse_distance_matches_brute_force():
    rng = np.random.default_rng(7)
    ids = rng.integers(0, 30, size=400).tolist()
    expect, last = [], {}
    for i, k in enumerate(ids):
        expect.append(-1 if k not in last else len(set(ids[last[k] + 1:i])))
        last[k] = i
    assert reuse_distances(ids, 30) == expect


def test_histogram_bins():
    assert reuse_histogram([-1, 0, 1, 2, 3, 4, 7, 8]) == {
        "cold": 1, "0": 1, "1-1": 1, "2-3": 2, "4-7": 2, "8-15": 1}


def test_alpha_fit_on_exact_power_law():
    counts = np.rint(1e6 * np.arange(1, 2001) ** -0.9)
    assert abs(fit_zipf_alpha(counts) - 0.9) < 0.01


def test_trace_stats_small(tmp_path):
    p = tmp_path / "t.csv"
    p.write_bytes((HEADER + "\n0,u1,a,GET,10,1.000\n1,u1,b,GET,20,1.000\n"
                 "2,u2,a,GET,10,1.000\n3,-,c,SET,5,1.000\n").encode("utf-8"))
    s = trace_stats(str(p))
    assert s["requests"] == 4 and s["unique_keys"] == 3
    assert abs(s["one_hit_wonder_fraction"] - 2 / 3) < 1e-9
    assert s["footprint_bytes"] == 35 and s["sessions"] == 2
    assert s["ops"] == {"GET": 3, "SET": 1}
    assert s["reuse_distance_histogram"] == {"cold": 3, "1-1": 1}


def test_w1_fitted_alpha_close_to_target_small(tmp_path):
    p = tmp_path / "w1.csv"
    write_lines(str(p), G.gen_w1(1.0, seed=0, n=300_000, universe=50_000))
    assert abs(trace_stats(str(p), with_reuse=False)["zipf_alpha_fit_ranks_1_1000"] - 1.0) < 0.05
