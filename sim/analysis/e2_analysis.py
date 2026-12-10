"""E2 analysis (Unit 8A): best heuristic, per-trace values, primary selection
on the validation window, and the H1 rules on the test window.

Protocol references: 13.2 best heuristic (alphabetical ties), 13.3 per-trace
value (mean over sizes of Form A against the best heuristic, learned miss
ratio averaged over the 5 seeds), 13.4 "learning helps overall", 13.5 "helps
on a trace" and the W2 control, 7.2 forms A and B, 7.3 summaries, 6.4 floor
(capacity < 100 objects is excluded), 9 "model late".

All numbers come from the results CSVs given on the command line.
"""
from __future__ import annotations

import csv
import glob
import math
from collections import defaultdict

import numpy as np
from scipy.stats import wilcoxon

from sim.analysis.headroom import H, POOL as POOL_U4

POOL = POOL_U4 + ("R1_cluster45_sampled",)     # 9 of the 11 units of 13.4 (D-110)
CONTROL = "W2_uniform"
REPORTED = ("W7_session", "W8_sizecost", "W9_session_sizecost")
CAP_FLOOR = 100
HELPS_MIN = 0.02
TAIL_MIN = -0.01


def parse_notes(s: str) -> dict:
    return dict(kv.split("=", 1) for kv in s.split(";") if "=" in kv)


def load_rows(patterns: list[str]) -> list[dict]:
    rows = []
    for pat in patterns:
        for p in sorted(glob.glob(pat)):
            with open(p, encoding="utf-8") as f:
                for r in csv.DictReader(f):
                    r.update(parse_notes(r["notes"]))
                    # workload_name() strips "_seed0.csv" only, so R1 rows say "...sampled.csv"
                    r["workload"] = r["workload"].removesuffix(".csv")
                    r["mr"] = 1.0 - float(r["hit_ratio"])
                    r["cache_size_frac"] = float(r["cache_size_frac"])
                    rows.append(r)
    return rows


def table(rows: list[dict]) -> dict:
    """t[(workload, frac, window)][policy] = {seed: mr} (seed '' for deterministic)."""
    t: dict = defaultdict(lambda: defaultdict(dict))
    for r in rows:
        t[(r["workload"], r["cache_size_frac"], r["window"])][r["policy"]][r["seed"]] = r["mr"]
    return t


def capacity(rows: list[dict]) -> dict:
    return {(r["workload"], r["cache_size_frac"]): int(r["capacity"]) for r in rows}


def best_heuristic(cell: dict) -> tuple[str, float]:
    names = sorted(p for p in H if p in cell)
    best = min(names, key=lambda p: cell[p][""])          # first minimum = alphabetical tie rule
    return best, cell[best][""]


def form_a(ref: float, mr: float) -> float:
    return (ref - mr) / ref if ref > 0 else math.nan


def form_b(ref: float, mr: float) -> float:
    if ref == 0 and mr == 0:
        return math.nan
    return (ref - mr) / ref if mr <= ref else -(mr - ref) / mr


def cells_of(base: dict, caps: dict, workload: str, window: str) -> list[float]:
    """Sizes of a trace that exist in the baselines and pass the floor of 6.4."""
    return sorted(f for (w, f, win) in base if w == workload and win == window
                  and caps[(w, f)] >= CAP_FLOOR)


def per_trace(base: dict, learned: dict, caps: dict, workload: str, policy: str,
              window: str) -> dict | None:
    """Per-trace value (13.3) and the pieces 13.5 needs. None if any size is missing."""
    sizes = cells_of(base, caps, workload, window)
    by_size, seeds_by_size = {}, defaultdict(dict)
    for f in sizes:
        runs = learned.get((workload, f, window), {}).get(policy)
        if not runs:
            return None
        _, ref = best_heuristic(base[(workload, f, window)])
        by_size[f] = form_a(ref, float(np.mean(list(runs.values()))))
        for s, mr in runs.items():
            seeds_by_size[s][f] = form_a(ref, mr)
    seed_values = {s: float(np.mean([v[f] for f in sizes])) for s, v in seeds_by_size.items()
                   if len(v) == len(sizes)}
    return {"value": float(np.mean(list(by_size.values()))), "by_size": by_size,
            "seed_values": seed_values, "n_sizes": len(sizes)}


def helps_on_trace(pt: dict, n_seeds: int = 5) -> bool:
    """13.5: every seed's per-trace value >= 2% and the seed-mean Form A >= -1% at every size."""
    return (len(pt["seed_values"]) == n_seeds
            and all(v >= HELPS_MIN for v in pt["seed_values"].values())
            and all(v >= TAIL_MIN for v in pt["by_size"].values()))


def overall(values: list[float]) -> dict:
    """13.4 parts 1-3 for one primary policy and measure (Holm applied by the caller)."""
    v = np.asarray(values, float)
    nz = v[v != 0]
    out = {"n_units": len(v), "mean": float(v.mean()), "p10": float(np.percentile(v, 10)),
           "median": float(np.median(v)), "min": float(v.min()), "n_nonzero": int(len(nz))}
    if len(nz) >= 6:
        out["p_raw"] = float(wilcoxon(nz, alternative="greater", method="exact").pvalue)
    else:
        out["p_raw"] = None                               # descriptive only
    return out


def holm(pvals: dict) -> dict:
    """Holm step-down adjusted p-values over the tests that were run."""
    items = sorted((p, k) for k, p in pvals.items() if p is not None)
    m, adj, run_max = len(items), {}, 0.0
    for i, (p, k) in enumerate(items):
        run_max = max(run_max, min(1.0, (m - i) * p))
        adj[k] = run_max
    return adj


def select(base: dict, learned: dict, caps: dict, policies: list[str],
           pool: tuple = POOL) -> tuple[str | None, list[tuple]]:
    """Choose the policy with the highest mean per-trace value over the pool on
    the validation window. Ties: list order (callers order by cost)."""
    scored = []
    for p in policies:
        vals = [per_trace(base, learned, caps, w, p, "val") for w in pool]
        if any(v is None for v in vals):
            continue
        scored.append((float(np.mean([v["value"] for v in vals])), -policies.index(p), p))
    if not scored:
        return None, []
    scored.sort(reverse=True)
    return scored[0][2], [(p, m) for m, _, p in scored]
