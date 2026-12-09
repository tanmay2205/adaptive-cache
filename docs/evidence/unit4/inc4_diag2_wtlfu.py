"""Diagnosis only: our W-TinyLFU + libCacheSim's documented differences:
(a) CBF sketch (from diag_wtlfu.py), (b) SLRU insert into the first segment
with room (probation 20% cap, then protected), (c) extra +1 to the candidate
after each contest (WTinyLFU.c line 449, not counted in the sample)."""
import glob, sys, importlib.util
sys.path.insert(0, sys.argv[1])
spec = importlib.util.spec_from_file_location("d1", sys.argv[2]); d1 = importlib.util.module_from_spec(spec)
sys.argv_saved = sys.argv; 
src = open(sys.argv[2]).read().split("cells = [")[0]; exec(src, d1.__dict__)
from sim.runner import load_trace, run, capacity_for
from sim.policies.modern import WTinyLFU

class CBF2(d1.CBF):
    def bump(self, key):
        ix = self.idx(key); m = min(self.c[x] for x in ix)
        for x in ix:
            if self.c[x] == m: self.c[x] += 1

class LcsLike(WTinyLFU):
    def on_insert(self, key, size, cost, t):
        self.sketch.add(key)
        self._win[key] = size; self._w_used += size
        prob_cap = self._m_cap - self._p_cap
        while self._w_used > self._w_cap and len(self._win) > 1:
            k, s = next(iter(self._win.items()))
            if self._prob_used + s <= prob_cap:
                tgt = "prob"
            elif self._prot_used + s <= self._p_cap:
                tgt = "prot"
            elif self._prob_used + self._prot_used + s <= self._m_cap:
                tgt = "prob"
            else:
                break
            del self._win[k]; self._w_used -= s
            if tgt == "prob": self._prob[k] = s; self._prob_used += s
            else: self._prot[k] = s; self._prot_used += s
    def victim(self):
        v = self._main_victim()
        if self._win and (self._w_used >= self._w_cap or v is None):
            c = next(iter(self._win))
            if v is not None:
                win = self.sketch.estimate(c) > self.sketch.estimate(v)
                self.sketch.bump(c)
                if win: return v
            return c
        return v

cells = [("W1_zipf_a0.6", .1), ("W3_loop", .01), ("W3_loop", .1), ("W5_shift", .01),
         ("W5_shift", .1), ("W6_burst", .01), ("W6_burst", .1), ("W1_zipf_a1.0", .01), ("W4_scan", .1)]
for w, s in cells:
    tr = load_trace(glob.glob(f"{sys.argv[1]}/data/workloads/run1/{w}_seed0.csv")[0])
    cap = capacity_for(tr, s); main = cap - max(1, int(cap * 0.01))
    p = LcsLike(cap, sketch=CBF2(main, 32 * main))
    print(w, s, cap, round(run(tr, p, cap, warmup=0).miss_ratio, 4), flush=True)
