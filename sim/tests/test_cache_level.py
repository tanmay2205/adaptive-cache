"""Cache-level arm (sim/policies/cache_level.py)."""
import random

import pytest

from sim.policies import cache_level as cl
from sim.policies.modern import S3FIFO
from sim.runner import Trace, run


def rand_trace(seed, n=60_000, nkeys=1500):
    """Contested toy trace: skewed reuse over more keys than the cache, phases
    of one-hit scans of changing length, so the small-queue share matters."""
    rng = random.Random(seed)
    keys = []
    for i in range(n):
        scan = 0.2 + 0.6 * ((i // 5000) % 2)
        keys.append(f"s{i}" if rng.random() < scan else f"k{int(nkeys * rng.random() ** 2)}")
    return Trace(tuple(keys), ("GET",) * n, (1,) * n, (1.0,) * n)


@pytest.fixture(autouse=True)
def small_window(monkeypatch):
    monkeypatch.setattr(cl, "WINDOW", 2000)


def test_default_share_is_s3fifo_exactly():
    tr = rand_trace(1, n=20_000)
    a, b = [], []
    run(tr, cl.S3FIFOTunable(200), 200, warmup=0, record=a)
    run(tr, S3FIFO(200), 200, warmup=0, record=b)
    assert a == b


def test_share_changes_behaviour():
    tr = rand_trace(2, n=20_000)
    h = {f: run(tr, cl.S3FIFOTunable(200, f), 200, warmup=0).hits for f in (0.01, 0.4)}
    assert h[0.01] != h[0.4]


def test_window_stats_hand_example():
    s = cl.window_stats(["a", "b", "a", "c"], {"c", "z"}, 6)
    assert s == pytest.approx([3 / 4, 2 / 3, 1 / 3, 2.0])


def test_no_model_before_switch_is_s3fifo():
    tr = rand_trace(3)
    m = cl.train(tr, 300, 40_000, seed=1)
    a, b = [], []
    run(tr, cl.CacheLevel(tr, 300, m, switch_at=len(tr) + 1), 300, warmup=0, record=a)
    run(tr, S3FIFO(300), 300, warmup=0, record=b)
    assert a == b


def test_decisions_do_not_depend_on_the_future():
    tr = rand_trace(4)
    m = cl.train(tr, 300, 30_000, seed=1)
    t0 = 47_000
    other = Trace(tr.keys[:t0] + tuple(f"z{i % 50}" for i in range(len(tr) - t0)),
                  tr.ops, tr.sizes, tr.costs)
    ra, rb = [], []
    pa, pb = cl.CacheLevel(tr, 300, m, 30_000), cl.CacheLevel(other, 300, m, 30_000)
    run(tr, pa, 300, warmup=0, record=ra)
    run(other, pb, 300, warmup=0, record=rb)
    assert [r for r in ra if r[0] < t0] == [r for r in rb if r[0] < t0]
    assert [h for h in pa.history if h[0] < t0] == [h for h in pb.history if h[0] < t0]
    assert pa.history and all(f in cl.CHOICES for _, f in pa.history)


def test_runner_cell(tmp_path):
    from sim.experiments.e2_cache_level import run_cell
    tr = rand_trace(5, n=40_000)
    p = tmp_path / "T_seed0.csv"
    lines = ["timestamp_ms,session_id,key,op,size_bytes,miss_cost_ms"] + [
        f"{i},-,{k},GET,1,1.000" for i, k in enumerate(tr.keys)]
    p.write_text("\n".join(lines) + "\n", newline="\n")
    run_cell(str(p), 0.05, [1, 2], str(tmp_path / "o"))
    import csv
    rows = list(csv.DictReader(open(tmp_path / "o" / "T__f0.05.csv", encoding="utf-8")))
    assert [r["seed"] for r in rows if "window=test" in r["notes"]] == ["1", "2"]
    assert all("requests=12000" in r["notes"] for r in rows if "window=test" in r["notes"])
