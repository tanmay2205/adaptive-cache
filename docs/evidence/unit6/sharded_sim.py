"""Scratch: the simulator's run loop, but with N independent shards chosen by
64-bit FNV-1a like cache/internal/store (capacity split base + 1 for the first
cap % N). Prints the unsharded and sharded hit ratio per policy."""
import math, sys
from sim.runner import load_trace, capacity_for, run
from sim.policies.classic import LFU, LRU
from sim.policies.fifo import FIFO
from sim.policies.modern import S3FIFO, SIEVE
MK = {"FIFO": lambda c: FIFO(), "LRU": lambda c: LRU(), "LFU": lambda c: LFU(),
      "SIEVE": lambda c: SIEVE(), "S3-FIFO": lambda c: S3FIFO(c)}

def fnv(k):
    h = 14695981039346656037
    for b in k.encode():
        h ^= b; h = (h * 1099511628211) & 0xFFFFFFFFFFFFFFFF
    return h

def sharded(tr, pol, cap, n):
    base, extra = divmod(cap, n)
    caps = [base + (i < extra) for i in range(n)]
    pols = [MK[pol](c) for c in caps]
    cached = [dict() for _ in range(n)]
    sh = {}
    start = math.floor(0.1 * len(tr)); req = hits = 0
    for t, (k, op) in enumerate(zip(tr.keys, tr.ops)):
        i = sh.get(k)
        if i is None:
            i = sh[k] = fnv(k) % n
        c, p = cached[i], pols[i]
        if op == "DELETE":
            if k in c:
                del c[k]; p.on_delete(k)
            continue
        if k in c:
            hit = True; p.on_hit(k, t)
        else:
            hit = False
            while len(c) + 1 > caps[i]:
                v = p.victim(); del c[v]; p.on_evict(v)
            c[k] = 1; p.on_insert(k, 1, 0.0, t)
        if t >= start:
            req += 1; hits += hit
    return hits / req

path, frac = sys.argv[1], float(sys.argv[2])
tr = load_trace(path); cap = capacity_for(tr, frac)
for pol in sys.argv[3:]:
    r = run(tr, MK[pol](cap), cap)
    print(f"{pol} frac {frac} cap {cap}: unsharded {r.hits/r.requests:.4f}  16 shards {sharded(tr, pol, cap, 16):.4f}", flush=True)
