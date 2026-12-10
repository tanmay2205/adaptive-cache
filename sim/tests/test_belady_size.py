"""Belady-size (protocol 12.3; built in Unit 7 for the L2 boundary, D-102)."""
import random

import pytest

from sim.policies.belady_size import BeladySize
from sim.policies.opt import OPT, next_use
from sim.runner import Trace, run


def rand_trace(seed, n=1500, nkeys=40, sizes=(1, 2, 3, 5, 8, 13), deletes=True):
    rng = random.Random(seed)
    size_of = {f"k{i}": rng.choice(sizes) for i in range(nkeys)}
    keys, ops = [], []
    for _ in range(n):
        k = f"k{int(rng.paretovariate(1.2)) % nkeys}"
        keys.append(k)
        ops.append("DELETE" if deletes and rng.random() < 0.03 else "GET")
    return Trace(tuple(keys), tuple(ops), tuple(size_of[k] for k in keys), tuple([1.0] * n))


class BruteBeladySize:
    """Reference: scan every cached object at each eviction (protocol 12.3)."""
    name = "BruteBeladySize"

    def __init__(self, trace):
        self.nxt = next_use(trace)
        self.info = {}   # key -> (next or None, size, last access)
        self.t = 0

    def before_request(self, t):
        self.t = t

    def on_insert(self, key, size, cost, t):
        self.info[key] = (self.nxt[t], size, t)

    def on_hit(self, key, t):
        self.info[key] = (self.nxt[t], self.info[key][1], t)

    def victim(self):
        def rank(item):
            k, (nx, size, last) = item
            if nx is None:                       # no future: first, largest size, then LRU
                return (1, size, -last)
            return (0, (nx - self.t) * size, size, -last)
        return max(self.info.items(), key=rank)[0]

    def on_evict(self, key):
        del self.info[key]

    on_delete = on_evict


@pytest.mark.parametrize("seed", range(6))
def test_object_mode_equals_opt(seed):
    tr = rand_trace(seed)
    for cap in (3, 10, 25):
        a = run(tr, BeladySize(tr), cap, mode="objects", warmup=0)
        b = run(tr, OPT(tr), cap, mode="objects", warmup=0)
        assert a.hits == b.hits, (seed, cap)


@pytest.mark.parametrize("seed", range(6))
def test_byte_mode_matches_brute_force(seed):
    tr = rand_trace(seed)
    for cap in (13, 40, 100):
        ra, rb = [], []
        run(tr, BeladySize(tr), cap, mode="bytes", warmup=0, record=ra)
        run(tr, BruteBeladySize(tr), cap, mode="bytes", warmup=0, record=rb)
        assert ra == rb, (seed, cap)


def test_hand_example_size_beats_distance():
    # cap 4 bytes. t0 A(size 3), t1 B(1); t2 C(1) needs room for 1 byte.
    # next uses: A at 5 (d=3 from t2, score 9), B at 3 (d=1, score 1).
    # Belady-size evicts A (larger distance x size); OPT by distance alone also A.
    # Make B farther but tiny: B next at 6 (d=4, score 4) < A's 9 -> still A.
    keys = ("A", "B", "C", "x", "x", "A", "B")
    tr = Trace(keys, ("GET",) * 7, (3, 1, 1, 1, 1, 3, 1), (1.0,) * 7)
    rec = []
    run(tr, BeladySize(tr), 4, mode="bytes", warmup=0, record=rec)
    assert rec[2] == (2, False, ("A",))
