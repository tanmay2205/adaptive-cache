"""Belady OPT: hand-checked cases and the sanity property (OPT never has more
misses than any other policy)."""
import random

import pytest

from sim.policies.classic import CLOCK, LFU, LRU
from sim.policies.fifo import FIFO
from sim.policies.opt import OPT, next_use
from sim.runner import make_trace, run


def outcome(keys, cap):
    tr = make_trace(keys.split())
    rec = []
    run(tr, OPT(tr), cap, warmup=0, record=rec)
    return ("".join("H" if h else "m" for _, h, _ in rec),
            [e[0] for _, _, e in rec if e])


def test_next_use():
    tr = make_trace("A B A C A".split())
    assert next_use(tr) == [2, None, 4, None, None]


def test_next_use_skips_delete():
    tr = make_trace(["A", "A", "A"], ops=["GET", "DELETE", "GET"])
    assert next_use(tr) == [2, None, None]


def test_opt_abaca():
    # C: next(A)=4, B never again -> evict B; A hits
    assert outcome("A B A C A", 2) == ("mmHmH", ["B"])


def test_opt_beats_lru_on_abcab():
    # C: next(A)=3, next(B)=4 -> evict B; A H; B m evicts (A or C: neither
    # requested again; C has the older last access? A last at 3, C at 2 -> C)
    assert outcome("A B C A B", 2) == ("mmmHm", ["B", "C"])
    tr = make_trace("A B C A B".split())
    assert run(tr, LRU(), 2, warmup=0).hits == 0


def test_opt_loop_one_larger_than_cache():
    # loop of 3 keys, cache 2: LRU never hits after warm-up; OPT hits about
    # half the time
    keys = "A B C " * 20
    tr = make_trace(keys.split())
    assert run(tr, LRU(), 2, warmup=0).hits == 0
    assert run(tr, OPT(tr), 2, warmup=0).hits >= 25


@pytest.mark.parametrize("seed", range(20))
def test_opt_never_worse(seed):
    rng = random.Random(seed)
    n_keys = rng.choice([5, 20, 80])
    keys = [f"k{int(rng.paretovariate(1.0)) % n_keys}" for _ in range(1500)]
    tr = make_trace(keys)
    for cap in (1, 3, 10):
        best = run(tr, OPT(tr), cap, warmup=0.1).hits
        for p in (FIFO(), LRU(), LFU(), CLOCK()):
            assert run(tr, p, cap, warmup=0.1).hits <= best, p.name
