"""Unit 3 miss-ratio curves: FIFO, LRU, LFU, CLOCK and OPT on every synthetic
workload at the six protocol cache sizes, object-count capacity (part of block
E1 Headroom; the modern baselines and byte capacity follow in Unit 4).

    python -m sim.experiments.mrc --trace-dir data/workloads/run1 \
        --out results/unit3/mrc_objects.csv

Rows follow the results CSV of blueprint 3.4; system-only columns are empty.
Deterministic policies, so seed is empty (protocol 10). Also checks the OPT
sanity property per cell and prints any violation.
"""
from __future__ import annotations

import argparse
import csv
import glob
import os
import time
from concurrent.futures import ProcessPoolExecutor

from sim.policies.classic import CLOCK, LFU, LRU
from sim.policies.fifo import FIFO
from sim.policies.opt import OPT
from sim.runner import capacity_for, load_trace, run

SIZES = (0.001, 0.01, 0.05, 0.10, 0.20, 0.40)      # protocol 8
HEADER = ("experiment_id,workload,policy,cache_size_frac,seed,hit_ratio,"
          "byte_hit_ratio,p50,p95,p99,throughput,cpu_pct,mem_mb,"
          "prefetch_accuracy,wasted_bytes,notes").split(",")
EXPERIMENT_ID = "E1-U3-classic-objects"


def workload_name(path: str) -> str:
    return os.path.basename(path).removesuffix("_seed0.csv")


def run_workload(path: str) -> tuple[list[dict], list[str]]:
    tr = load_trace(path)
    name = workload_name(path)
    rows, problems = [], []
    for frac in SIZES:
        cap = capacity_for(tr, frac)
        res = {P.name: run(tr, P(), cap) for P in (FIFO, LRU, LFU, CLOCK)}
        res["OPT"] = run(tr, OPT(tr), cap)
        for pname, r in res.items():
            if pname != "OPT" and r.hits > res["OPT"].hits:
                problems.append(f"{name} {frac} {pname} beats OPT")
            rows.append({
                "experiment_id": EXPERIMENT_ID, "workload": name,
                "policy": pname, "cache_size_frac": frac, "seed": "",
                "hit_ratio": f"{r.hits / r.requests:.6f}",
                "byte_hit_ratio": f"{r.bytes_hit / r.bytes_requested:.6f}",
                "notes": f"capacity={cap};requests={r.requests};"
                         f"hits={r.hits}",
            })
    return rows, problems


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--trace-dir", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--workers", type=int, default=6)
    a = ap.parse_args(argv)
    paths = sorted(glob.glob(os.path.join(a.trace_dir, "*.csv")))
    t0 = time.time()
    with ProcessPoolExecutor(a.workers) as ex:
        outs = list(ex.map(run_workload, paths))
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    problems = []
    with open(a.out, "w", encoding="utf-8", newline="\n") as f:
        w = csv.DictWriter(f, HEADER, lineterminator="\n")
        w.writeheader()
        for rows, probs in outs:
            w.writerows(rows)
            problems += probs
    n = sum(len(r) for r, _ in outs)
    print(f"workloads={len(paths)} rows={n} seconds={time.time() - t0:.0f}")
    print(f"opt_sanity_violations={len(problems)}")
    for p in problems:
        print("VIOLATION", p)
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
