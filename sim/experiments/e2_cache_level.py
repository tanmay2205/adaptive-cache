"""E2 cache-level arm runs (Unit 8A, D-113): per (trace, size), build the
training pairs on the training segment, fit one tree per policy seed (1-5),
replay the full trace, and score the test window (and val, post-model).

    python -m sim.experiments.e2_cache_level --out-dir results/unit8a/e2_cache_level TRACE...
"""
from __future__ import annotations

import argparse
import csv
import os
import time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, as_completed

from ml.dataset import split_points
from sim.experiments.e2_baselines import window_counts
from sim.experiments.mrc import HEADER, SIZES, workload_name
from sim.policies import cache_level as cl
from sim.runner import capacity_for, load_trace, run


def run_cell(trace_path: str, frac: float, seeds: list[int], out_dir: str) -> str:
    t0 = time.time()
    tr = load_trace(trace_path)
    n = len(tr)
    a, b = split_points(n)
    cap = capacity_for(tr, frac)
    X, y = cl.training_data(tr, cap, a)
    name = workload_name(trace_path).removesuffix(".csv")
    rows = []
    for seed in seeds:
        pol = cl.CacheLevel(tr, cap, cl.fit(X, y, seed), switch_at=a)
        rec: list = []
        run(tr, pol, cap, warmup=a / n, record=rec)
        start = pol.history[0][0] if pol.history else None
        shares = Counter(f for _, f in pol.history)
        for wname, lo, hi in [("test", b, n), ("val", a, b)] + ([("post_model", start, n)] if start else []):
            req, hits = window_counts(rec, lo, hi)
            rows.append({
                "experiment_id": "E2-U8A-cache-level-test", "workload": name, "policy": pol.name,
                "cache_size_frac": frac, "seed": seed,
                "hit_ratio": f"{hits / req:.6f}", "byte_hit_ratio": f"{hits / req:.6f}",
                "notes": f"window={wname};start={lo};end={hi};capacity={cap};requests={req};"
                         f"hits={hits};model_start={start};train_windows={len(y)};"
                         f"target_shares={dict(sorted(Counter(y.tolist()).items()))};"
                         f"chosen_shares={dict(sorted(shares.items()))}".replace(",", " "),
            })
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, f"{name}__f{frac}.csv")
    with open(out + ".tmp", "w", encoding="utf-8", newline="\n") as f:
        w = csv.DictWriter(f, HEADER, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    os.replace(out + ".tmp", out)
    return f"{name} {frac}: {time.time() - t0:.0f}s"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("traces", nargs="+")
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--seeds", nargs="+", type=int, default=[1, 2, 3, 4, 5])
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args(argv)
    jobs = [(tp, f) for tp in a.traces for f in SIZES if not os.path.exists(
        os.path.join(a.out_dir, f"{workload_name(tp).removesuffix('.csv')}__f{f}.csv"))]
    print(f"jobs to run: {len(jobs)}", flush=True)
    with ProcessPoolExecutor(a.workers) as ex:
        for fu in as_completed([ex.submit(run_cell, tp, f, a.seeds, a.out_dir) for tp, f in jobs]):
            print(fu.result(), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
