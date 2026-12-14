"""Cost table for learned eviction in the simulator (blueprint Phase 8 "cost
measurement", Unit 8A; simulator side only, the Go system side is Unit 8B).

For each cell (trace, size) and each primary (D-112), per repetition:
  - replay requests [0, a + M): the fallback S3-FIFO until a (end of the
    training segment, D-110), then the model decides; M = 100,000 requests
    are measured after a;
  - time per scoring call (one model call on the K candidates' feature rows);
  - time per eviction decision (victim(): sample K keys, compute their
    features, score, argmin);
  - simulator throughput over [a, a + M) against plain S3-FIFO (the fallback
    with no model, protocol 13.6) on the same requests and capacity.
Memory (one measurement per cell, not a timing): model parameter bytes, and the
feature state at a + M (keys tracked and deep size in bytes, sys.getsizeof).

Timings are Python simulator timings on the owner's laptop; they are not the
Go system's cost and are not used for the H4 limits of 13.6 (those are system
numbers, E3). Repetitions run one after another in one process.

    python -m sim.experiments.e2_cost --reps 5
"""
from __future__ import annotations

import argparse
import csv
import os
import sys
import time

import numpy as np

from ml.dataset import dataset_name, split_points
from ml.train import fit, load
from sim.policies.learned import Learned
from sim.policies.modern import S3FIFO
from sim.runner import Trace, capacity_for, load_trace, run


TRACES = ("data/workloads/run1/W1_zipf_a1.0_seed0.csv", "data/prepared/R1_cluster45_sampled.csv")
SIZES = (0.01, 0.1, 0.4)
PRIMARIES = (("lr", "l3", 16), ("g20", "l3", 8))
M = 100_000
OUT = "results/unit8a/e2_cost.csv"


class _Clock:
    """Wall time of requests [a, a + M), taken from before_request."""

    def __init__(self, a: int, end: int):
        self.a, self.end, self.t0, self.t1 = a, end, None, None

    def tick(self, t: int) -> None:
        if t == self.a:
            self.t0 = time.perf_counter_ns()
        elif t == self.end - 1:
            self.t1 = time.perf_counter_ns()


class TimedS3FIFO(S3FIFO):
    def __init__(self, capacity: int, clock: _Clock):
        super().__init__(capacity)
        self.clock = clock

    def before_request(self, t: int) -> None:
        self.clock.tick(t)


def model_bytes(model) -> int:
    """Bytes of the numeric parameters the scorer uses."""
    total = 0
    for v in model.scorer.__defaults__ or ():
        if isinstance(v, np.ndarray):
            total += v.nbytes
        elif hasattr(v, "__dict__"):                          # CompiledForest
            total += sum(a.nbytes for a in vars(v).values() if isinstance(a, np.ndarray))
        elif isinstance(v, float):
            total += 8
    return total


def deep_size(fs) -> int:
    n = sys.getsizeof(fs.keys)
    for key, k in fs.keys.items():
        n += sys.getsizeof(key) + sys.getsizeof(k) + sys.getsizeof(k.times)
        n += sum(sys.getsizeof(x) for x in k.times)
        if hasattr(k, "__dict__"):
            n += sys.getsizeof(k.__dict__)
    return n


def measure(tr: Trace, cap: int, model, K: int, window: int, a: int, seed: int) -> dict:
    end = a + M
    sub = Trace(tr.keys[:end], tr.ops[:end], tr.sizes[:end], tr.costs[:end])
    clock = _Clock(a, end)
    score_ns, victim_ns = [], []
    raw = model.scorer

    def scorer(X):
        s = time.perf_counter_ns()
        out = raw(X)
        score_ns.append(time.perf_counter_ns() - s)
        return out

    pol = Learned(sub, cap, scorer, K=K, seed=seed, switch_at=a, window=window)
    base_victim, base_tick = pol.victim, pol.before_request

    def victim():
        s = time.perf_counter_ns()
        v = base_victim()
        if pol.model_start is not None and pol._fallback is None:
            victim_ns.append(time.perf_counter_ns() - s)
        return v

    def tick(t):
        clock.tick(t)
        base_tick(t)

    pol.victim, pol.before_request = victim, tick
    run(sub, pol, cap, warmup=a / end)
    learned_s = (clock.t1 - clock.t0) / 1e9
    c2 = _Clock(a, end)
    run(sub, TimedS3FIFO(cap, c2), cap, warmup=a / end)
    base_s = (c2.t1 - c2.t0) / 1e9
    return {"decisions": len(victim_ns),
            "score_us_median": float(np.median(score_ns)) / 1e3 if score_ns else float("nan"),
            "score_us_p99": float(np.percentile(score_ns, 99)) / 1e3 if score_ns else float("nan"),
            "evict_us_median": float(np.median(victim_ns)) / 1e3 if victim_ns else float("nan"),
            "evict_us_p99": float(np.percentile(victim_ns, 99)) / 1e3 if victim_ns else float("nan"),
            "learned_req_per_s": M / learned_s, "s3fifo_req_per_s": M / base_s,
            "throughput_loss_pct": 100 * (1 - base_s / learned_s),
            "feature_keys": len(pol._fs.keys), "feature_bytes": deep_size(pol._fs)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=5)
    ap.add_argument("--traces", nargs="+", default=list(TRACES))
    ap.add_argument("--sizes", nargs="+", type=float, default=list(SIZES))
    ap.add_argument("--out", default=OUT)
    a_ = ap.parse_args(argv)
    cols = ["workload", "cache_size_frac", "capacity", "policy", "rep", "K", "model_bytes",
            "decisions", "score_us_median", "score_us_p99", "evict_us_median", "evict_us_p99",
            "learned_req_per_s", "s3fifo_req_per_s", "throughput_loss_pct", "feature_keys", "feature_bytes"]
    with open(a_.out, "w", newline="\n", encoding="utf-8") as f:
        w = csv.DictWriter(f, cols)
        w.writeheader()
        for tp in a_.traces:
            tr = load_trace(tp)
            a, _ = split_points(len(tr))
            name = os.path.basename(tp).removesuffix(".csv").removesuffix("_seed0")
            for frac in a_.sizes:
                df, man = load(os.path.join("data/datasets", dataset_name(tp, frac, 0)))
                cap = capacity_for(tr, frac)
                window = man["features"]["window_W"]
                for config, label, K in PRIMARIES:
                    model = fit(df, label, config)
                    for rep in range(1, a_.reps + 1):
                        r = measure(tr, cap, model, K, window, a, seed=rep)
                        row = {"workload": name, "cache_size_frac": frac, "capacity": cap,
                               "policy": f"Learned-{config}-{label}-K{K}", "rep": rep, "K": K,
                               "model_bytes": model_bytes(model), **r}
                        w.writerow(row)
                        f.flush()
                        print(f"{name} f{frac} {row['policy']} rep {rep}: score {r['score_us_median']:.1f} us, "
                              f"evict {r['evict_us_median']:.1f} us, loss {r['throughput_loss_pct']:.1f}%", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
