"""Trace statistics (blueprint Phase 2): requests, unique keys, one-hit-wonder
fraction, fitted Zipf alpha, size and cost distribution, sessions, and a
reuse-distance histogram.

Usage: python -m sim.workloads.stats TRACE.csv [...] --out-dir results/workloads/stats

Definitions (decision D-049):
- one-hit-wonder fraction = keys requested exactly once / unique keys.
- Zipf alpha = minus the least-squares slope of log(count) on log(rank) over
  the 1000 most requested keys (ranks 1-1000, fewer if the trace has fewer).
- reuse distance of a request = number of distinct other keys requested since
  the previous request to the same key; a first request is "cold".
  Histogram bins: 0, 1, 2-3, 4-7, ... (powers of two).
"""
from __future__ import annotations

import argparse
import json
import os
from collections import Counter

import numpy as np

from .trace_format import iter_rows

ALPHA_FIT_RANKS = 1000


def fit_zipf_alpha(counts: np.ndarray, top: int = ALPHA_FIT_RANKS) -> float:
    c = np.sort(np.asarray(counts, dtype=np.float64))[::-1][:top]
    c = c[c > 0]
    if len(c) < 2:
        return float("nan")
    r = np.arange(1, len(c) + 1, dtype=np.float64)
    return float(-np.polyfit(np.log(r), np.log(c), 1)[0])


def reuse_distances(ids: list[int], n_keys: int) -> list[int]:
    """-1 for a cold request, else the reuse distance. O(N log N), Fenwick tree
    over positions marking each key's most recent request."""
    n = len(ids)
    tree = [0] * (n + 1)

    def add(i: int, v: int) -> None:
        i += 1
        while i <= n:
            tree[i] += v
            i += i & -i

    def prefix(i: int) -> int:        # sum of marks at positions < i
        s = 0
        while i > 0:
            s += tree[i]
            i -= i & -i
        return s

    last = [-1] * n_keys
    out = []
    for pos, k in enumerate(ids):
        p = last[k]
        if p < 0:
            out.append(-1)
        else:
            out.append(prefix(pos) - prefix(p + 1))
            add(p, -1)
        add(pos, 1)
        last[k] = pos
    return out


def reuse_histogram(dists: list[int]) -> dict[str, int]:
    h: Counter = Counter()
    for d in dists:
        if d < 0:
            h["cold"] += 1
        elif d == 0:
            h["0"] += 1
        else:
            b = d.bit_length() - 1
            h[f"{1 << b}-{(1 << (b + 1)) - 1}"] += 1
    def order(k):
        return -1 if k == "cold" else int(k.split("-")[0])
    return {k: h[k] for k in sorted(h, key=order)}


def summary(values: np.ndarray) -> dict:
    if len(values) == 0:
        return {}
    q = np.percentile(values, [50, 90, 99])
    return {"min": int(values.min()), "p50": float(q[0]), "p90": float(q[1]),
            "p99": float(q[2]), "max": int(values.max()), "mean": float(values.mean())}


def trace_stats(path: str, with_reuse: bool = True) -> dict:
    key_id: dict[str, int] = {}
    ids, sizes_req, obj_size, obj_cost = [], [], [], []
    ops: Counter = Counter()
    sess: Counter = Counter()
    with open(path, "r", encoding="utf-8", newline="") as f:
        for _, fl in iter_rows(f):
            k = fl[2]
            kid = key_id.get(k)
            if kid is None:
                kid = key_id[k] = len(key_id)
                obj_size.append(int(fl[4]))
                obj_cost.append(fl[5])
            ids.append(kid)
            sizes_req.append(int(fl[4]))
            ops[fl[3]] += 1
            if fl[1] != "-":
                sess[fl[1]] += 1
    counts = np.bincount(np.asarray(ids, dtype=np.int64), minlength=len(key_id))
    unique = len(key_id)
    out = {
        "trace": os.path.basename(path),
        "requests": len(ids),
        "unique_keys": unique,
        "one_hit_wonder_fraction": float((counts == 1).sum() / unique) if unique else 0.0,
        "zipf_alpha_fit_ranks_1_1000": fit_zipf_alpha(counts),
        "ops": dict(ops),
        "object_size_bytes": summary(np.asarray(obj_size)),
        "request_size_bytes": summary(np.asarray(sizes_req)),
        "footprint_bytes": int(np.sum(obj_size, dtype=np.int64)),
        "miss_cost_ms_objects": dict(Counter(obj_cost).most_common(10)),
        "sessions": len(sess),
        "mean_requests_per_session": (float(np.mean(list(sess.values()))) if sess else 0.0),
        "smallest_cache_objects_at_0.1pct": unique // 1000,
    }
    if with_reuse:
        out["reuse_distance_histogram"] = reuse_histogram(reuse_distances(ids, unique))
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("traces", nargs="+")
    ap.add_argument("--out-dir", default="results/workloads/stats")
    ap.add_argument("--no-reuse", action="store_true")
    a = ap.parse_args(argv)
    os.makedirs(a.out_dir, exist_ok=True)
    for t in a.traces:
        s = trace_stats(t, with_reuse=not a.no_reuse)
        name = os.path.splitext(os.path.basename(t))[0]
        with open(os.path.join(a.out_dir, name + ".json"), "w", encoding="utf-8", newline="\n") as f:
            json.dump(s, f, indent=2)
            f.write("\n")
        print(f"{name}: requests={s['requests']} unique={s['unique_keys']} "
              f"ohw={s['one_hit_wonder_fraction']:.3f} "
              f"alpha={s['zipf_alpha_fit_ranks_1_1000']:.3f}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
