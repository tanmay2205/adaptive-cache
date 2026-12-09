"""Diagnosis only (not a baseline): our W-TinyLFU queues with a sketch shaped
like libCacheSim's: one minimal-increment counting Bloom filter, entries =
main size, error 0.001, unbounded counters, halve every 32 x main accesses,
no doorkeeper."""
import glob, hashlib, math, sys
sys.path.insert(0, sys.argv[1])
from sim.runner import load_trace, run, capacity_for
from sim.policies.modern import WTinyLFU

class CBF:
    def __init__(self, entries, sample):
        bpe = -math.log(0.001) / (math.log(2) ** 2)
        self.k = math.ceil(0.693147180559945 * bpe)
        self.n = max(math.ceil(bpe * entries), 2 * self.k)
        self.c = [0] * self.n; self.sample = sample; self.cnt = 0; self.memo = {}
    def idx(self, key):
        s = self.memo.get(key)
        if s is None:
            d = hashlib.blake2b(key.encode(), digest_size=8).digest()
            a, b = int.from_bytes(d[:4], "little"), int.from_bytes(d[4:], "little")
            s = self.memo[key] = [(a + i * b) % self.n for i in range(self.k)]
        return s
    def add(self, key):
        ix = self.idx(key); m = min(self.c[x] for x in ix)
        for x in ix:
            if self.c[x] == m: self.c[x] += 1
        self.cnt += 1
        if self.cnt >= self.sample:
            self.cnt = 0; self.c = [v >> 1 for v in self.c]
    def estimate(self, key):
        return min(self.c[x] for x in self.idx(key))

cells = [("W1_zipf_a0.6", .1), ("W3_loop", .01), ("W3_loop", .1), ("W5_shift", .01),
         ("W5_shift", .1), ("W6_burst", .01), ("W6_burst", .1)]
for w, s in cells:
    tr = load_trace(glob.glob(f"{sys.argv[1]}/data/workloads/run1/{w}_seed0.csv")[0])
    cap = capacity_for(tr, s)
    p = WTinyLFU(cap); main = cap - max(1, int(cap * 0.01))
    p.sketch = CBF(main, 32 * main)
    print(w, s, cap, round(run(tr, p, cap, warmup=0).miss_ratio, 4), flush=True)
