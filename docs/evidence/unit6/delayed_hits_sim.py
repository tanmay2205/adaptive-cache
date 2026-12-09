"""Evidence script (D-095): LRU on a trace prefix with requests arriving at a
fixed rate and misses filled only after the backend delay of the key's class
(FNV-1a mod 3: 5, 20, 100 ms; jitter ignored). A GET for a key whose fetch is
still in flight counts as a miss (the server's singleflight answer is X-Cache
MISS). Prints the instant-fill (simulator) and delayed-fill hit ratios.

    python docs/evidence/unit6/delayed_hits_sim.py TRACE CAPACITY [RATE] [LIMIT]
"""
import heapq, math, sys
from collections import OrderedDict
sys.path.insert(0, ".")
from sim.runner import load_trace

DELAYS = (0.005, 0.020, 0.100)

def fnv(k):
    h = 14695981039346656037
    for b in k.encode():
        h ^= b; h = (h * 1099511628211) & 0xFFFFFFFFFFFFFFFF
    return h

def lru(keys, ops, cap, rate, delayed):
    c = OrderedDict(); pend = {}; heap = []
    start = math.floor(0.1 * len(keys)); req = hits = 0
    def put(k):
        if k in c: c.move_to_end(k)
        else:
            c[k] = 1
            if len(c) > cap: c.popitem(last=False)
    for i, (k, op) in enumerate(zip(keys, ops)):
        t = i / rate
        while heap and heap[0][0] <= t:
            _, kk = heapq.heappop(heap); pend.pop(kk, None); put(kk)
        if op == "DELETE":
            c.pop(k, None); continue
        hit = k in c
        if hit:
            c.move_to_end(k)
        elif op == "SET" or not delayed:
            put(k)
        elif k not in pend:
            pend[k] = 1; heapq.heappush(heap, (t + DELAYS[fnv(k) % 3], k))
        if i >= start:
            req += 1; hits += hit
    return hits / req

path, cap = sys.argv[1], int(sys.argv[2])
rate = float(sys.argv[3]) if len(sys.argv) > 3 else 2000
limit = int(sys.argv[4]) if len(sys.argv) > 4 else 200_000
tr = load_trace(path); n = min(limit, len(tr))
keys, ops = tr.keys[:n], tr.ops[:n]
print(f"{path} cap {cap} rate {rate}: instant fill {lru(keys, ops, cap, rate, False):.4f}, delayed fill {lru(keys, ops, cap, rate, True):.4f}")
