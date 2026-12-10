"""E2 baselines (Unit 8A): every heuristic of H (protocol B3) and OPT, scored
on the validation and test segments (protocol 13.1), object-count capacity,
the six sizes of protocol 8, on every E2 trace.

Protocol 13.1: a comparison that involves a learned component is scored on
the test segment, and every policy in it, heuristics included, is scored on
that same segment; every policy runs over the whole trace from its first
request. Protocol 13.2: all of H is run before any learned policy is scored.
The validation segment is recorded too, for choosing the primary learned
configurations (13.4) without touching the test segment.

One run per cell (deterministic policies, protocol 10). Rows follow the
Results CSV; notes carry window, capacity, requests and hits.

    python -m sim.experiments.e2_baselines --out results/unit8a/e2_baselines.csv \
        data/workloads/run1/W*_seed0.csv data/prepared/R1_cluster45_sampled.csv
"""
from __future__ import annotations

import argparse
import csv
import os
import time
from concurrent.futures import ProcessPoolExecutor

from ml.dataset import split_points
from sim.experiments.mrc import HEADER, SIZES, workload_name
from sim.policies.classic import CLOCK, LFU, LRU
from sim.policies.fifo import FIFO
from sim.policies.modern import S3FIFO, SIEVE, WTinyLFU
from sim.policies.opt import OPT
from sim.runner import capacity_for, load_trace, run

HEURISTICS = (lambda cap, tr: FIFO(), lambda cap, tr: LRU(), lambda cap, tr: LFU(),
              lambda cap, tr: CLOCK(), lambda cap, tr: SIEVE(), lambda cap, tr: S3FIFO(cap),
              lambda cap, tr: WTinyLFU(cap))
REFERENCES = (lambda cap, tr: OPT(tr),)
EXPERIMENT_ID = "E2-U8A-baselines-objects"


def window_counts(rec: list, lo: int, hi: int) -> tuple[int, int]:
    """(requests, hits) among recorded requests with lo <= t < hi."""
    req = hits = 0
    for t, hit, _ in rec:
        if lo <= t < hi:
            req += 1
            hits += hit
    return req, hits


def run_trace(path: str) -> list[dict]:
    tr = load_trace(path)
    name = workload_name(path)
    n = len(tr)
    a, b = split_points(n)
    rows = []
    for frac in SIZES:
        cap = capacity_for(tr, frac)
        for make in HEURISTICS + REFERENCES:
            pol = make(cap, tr)
            rec: list = []
            run(tr, pol, cap, warmup=a / n, record=rec)   # counts from the validation start
            for window, lo, hi in (("val", a, b), ("test", b, n)):
                req, hits = window_counts(rec, lo, hi)
                rows.append({
                    "experiment_id": EXPERIMENT_ID, "workload": name, "policy": pol.name,
                    "cache_size_frac": frac, "seed": "",
                    "hit_ratio": f"{hits / req:.6f}",
                    "byte_hit_ratio": f"{hits / req:.6f}",   # object count: every size is 1
                    "notes": f"window={window};start={lo};end={hi};capacity={cap};"
                             f"requests={req};hits={hits}",
                })
    return rows


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("traces", nargs="+")
    ap.add_argument("--out", required=True)
    ap.add_argument("--workers", type=int, default=8)
    a = ap.parse_args(argv)
    t0 = time.time()
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    with ProcessPoolExecutor(a.workers) as ex:
        outs = list(ex.map(run_trace, a.traces))
    with open(a.out, "w", encoding="utf-8", newline="\n") as f:
        w = csv.DictWriter(f, HEADER, lineterminator="\n")
        w.writeheader()
        for rows in outs:
            w.writerows(rows)
    problems = []
    for rows in outs:
        cells = {}
        for r in rows:
            cells.setdefault((r["workload"], r["cache_size_frac"], r["notes"].split(";")[0]), {})[
                r["policy"]] = float(r["hit_ratio"])
        for key, by in cells.items():
            for p, h in by.items():
                if p != "OPT" and h > by["OPT"] + 1e-12:
                    problems.append(f"{key} {p} beats OPT")
    print(f"traces={len(a.traces)} rows={sum(len(r) for r in outs)} seconds={time.time() - t0:.0f}")
    # OPT has the fewest misses over the whole trace and every prefix, but not
    # necessarily inside a later window (another policy may reach it in a
    # better state), so this is information, not a failure.
    print(f"cells_where_a_heuristic_beats_OPT_in_the_window={len(problems)} (information)")
    for p in problems:
        print("INFO", p)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
