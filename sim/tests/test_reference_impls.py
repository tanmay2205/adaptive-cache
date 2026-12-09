"""Differential test: each fast policy must give exactly the same hit/miss and
eviction sequence as a slow, plain-list reference written separately from the
textbook rule. This is an internal check, not a substitute for the libCacheSim
cross-check of the blueprint."""
import random

import pytest

from sim.policies.classic import CLOCK, LFU, LRU
from sim.policies.fifo import FIFO
from sim.policies.opt import OPT
from sim.runner import make_trace, run


def reference(kind, keys, cap):
    """Return [(hit, evicted_key_or_None)] using O(n) list scans."""
    cache = []            # list of keys, order meaning depends on kind
    last = {}             # key -> last access index
    count = {}            # key -> count while cached (LFU)
    bit = {}              # key -> reference bit (CLOCK)
    out = []
    for t, k in enumerate(keys):
        if k in cache:
            last[k] = t
            count[k] = count[k] + 1
            bit[k] = True
            out.append((True, None))
            continue
        ev = None
        if len(cache) == cap:
            if kind in ("FIFO", "LRU"):
                ev = (cache[0] if kind == "FIFO"
                      else min(cache, key=lambda x: last[x]))
            elif kind == "LFU":
                ev = min(cache, key=lambda x: (count[x], last[x]))
            elif kind == "CLOCK":
                while bit[cache[0]]:
                    bit[cache[0]] = False
                    cache.append(cache.pop(0))
                ev = cache[0]
            elif kind == "OPT":
                def nxt(x):
                    for j in range(t + 1, len(keys)):
                        if keys[j] == x:
                            return (0, j)
                    return (1, -last[x])      # no future: oldest last first
                ev = max(cache, key=nxt)
            cache.remove(ev)
        cache.append(k)
        last[k] = t
        count[k] = 1
        bit[k] = False
        out.append((False, ev))
    return out


@pytest.mark.parametrize("seed", range(12))
@pytest.mark.parametrize("kind", ["FIFO", "LRU", "LFU", "CLOCK", "OPT"])
def test_fast_equals_reference(kind, seed):
    rng = random.Random(seed)
    n_keys = rng.choice([4, 12, 40])
    keys = [f"k{min(int(rng.expovariate(0.15)), n_keys)}" for _ in range(600)]
    cap = rng.choice([1, 2, 5, 9])
    tr = make_trace(keys)
    pol = {"FIFO": FIFO, "LRU": LRU, "LFU": LFU, "CLOCK": CLOCK}.get(kind)
    p = OPT(tr) if kind == "OPT" else pol()
    rec = []
    run(tr, p, cap, warmup=0, record=rec)
    fast = [(h, e[0] if e else None) for _, h, e in rec]
    assert fast == reference(kind, keys, cap)
