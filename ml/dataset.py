"""Dataset builder for learned eviction (blueprint Phase 7, Unit 7).

One pass over a prepared trace:
- Time split (protocol 13.1): training [0, 0.5N), validation [0.5N, 0.7N),
  test [0.7N, N) by request index; the index order is the timestamp order
  (the trace format requires non-decreasing timestamps).
- A reference LRU cache of the target capacity (object count) runs over the
  whole trace. At an eviction moment t >= warm start (protocol 9: 0.1N), with
  probability `rate`, up to `candidates` objects are drawn uniformly from the
  cache: the situation a sampling learned policy will score (blueprint Phase
  8). Each drawn object o gives one row: features of o at t (ml/features.py,
  past only) and labels L1/L2/L3 (ml/labels.py) computed inside the row's
  segment.
- Settings that depend on data come from the training segment only: H (L1 and
  the feature window), B (L2) and the sampling rate.
- A manifest records everything needed to rebuild the dataset (versioning).
Decisions: D-102, D-103, D-105.

CLI: python -m ml.dataset TRACE --frac 0.1 --seed 0 [--out data/datasets]
"""
from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import json
import math
import os
import random
import subprocess
from collections import OrderedDict

from ml.features import FEATURE_NAMES, FEATURE_SPEC, MISSING, FeatureState
from ml.labels import horizon, l2_boundary
from sim.policies.opt import next_use
from sim.runner import Trace, footprint

SEGMENTS = ("train", "val", "test")
SPLIT = (0.5, 0.2, 0.3)       # protocol 13.1 ASSUMPTION
WARMUP = 0.10                 # protocol 9
CANDIDATES = 8                # rows per sampled eviction moment (D-105)
MAX_TRAIN_ROWS = 200_000      # sets the sampling rate from the training segment (D-105)
LABEL_SPEC = {
    "l1": "1 if the next request of the object (inside the row's segment) is within H requests",
    "l2": "relaxed-Belady label (protocol 12.4): 1 ('needed soon') if the next request is within B "
          "requests; None if the cell has no boundary",
    "l3": "ln(1 + min(d, L)); d = distance to the next request inside the segment, L = segment "
          "length; no next request -> ln(1 + L)",
}


def split_points(n: int) -> tuple[int, int]:
    """(validation start, test start) for n requests."""
    return math.floor(SPLIT[0] * n), math.floor((SPLIT[0] + SPLIT[1]) * n)


def _slice(tr: Trace, a: int, b: int) -> Trace:
    return Trace(tr.keys[a:b], tr.ops[a:b], tr.sizes[a:b], tr.costs[a:b])


def _digest(tr: Trace) -> str:
    h = hashlib.sha256()
    for k, op, s, c in zip(tr.keys, tr.ops, tr.sizes, tr.costs):
        h.update(f"{k},{op},{s},{c!r}\n".encode())
    return h.hexdigest()


class _Cache:
    """Object-count LRU with O(1) uniform sampling of cached keys."""

    def __init__(self, capacity: int):
        self.cap = capacity
        self.order: OrderedDict[str, None] = OrderedDict()
        self.items: list[str] = []
        self.pos: dict[str, int] = {}

    def _drop(self, k: str) -> None:
        i = self.pos.pop(k)
        last = self.items.pop()
        if last != k:
            self.items[i] = last
            self.pos[last] = i
        del self.order[k]

    def delete(self, k: str) -> None:
        if k in self.pos:
            self._drop(k)

    def full_miss(self, k: str) -> bool:
        """True if accessing k now will evict (miss with a full cache)."""
        return k not in self.pos and len(self.items) >= self.cap

    def access(self, k: str) -> None:
        if k in self.pos:
            self.order.move_to_end(k)
            return
        if len(self.items) >= self.cap:
            self._drop(next(iter(self.order)))
        self.order[k] = None
        self.pos[k] = len(self.items)
        self.items.append(k)


def _count_evictions(tr: Trace, capacity: int, start: int, end: int) -> int:
    c, n = _Cache(capacity), 0
    for t in range(end):
        k, op = tr.keys[t], tr.ops[t]
        if op == "DELETE":
            c.delete(k)
            continue
        if t >= start and c.full_miss(k):
            n += 1
        c.access(k)
    return n


def build(tr: Trace, capacity: int, seed: int, candidates: int = CANDIDATES,
          max_train_rows: int = MAX_TRAIN_ROWS) -> tuple[list[dict], dict]:
    """Rows and manifest for one trace and capacity (object count)."""
    n = len(tr)
    a, b = split_points(n)
    warm = math.floor(WARMUP * n)
    bounds = {"train": (0, a), "val": (a, b), "test": (b, n)}
    train = _slice(tr, 0, a)
    # Settings from the training segment only.
    H = horizon(train.keys, capacity)
    B, b_count = l2_boundary(train, capacity, warm_start=warm)
    ev = _count_evictions(tr, capacity, warm, a)
    rate = 1.0 if ev == 0 else min(1.0, max_train_rows / (candidates * ev))
    # Next use inside each segment: seg_next[s][j - lo] is a global index or None.
    seg_next: dict[str, list] = {}
    seg_first: dict[str, dict] = {}
    for s, (lo, hi) in bounds.items():
        nx = next_use(_slice(tr, lo, hi))
        seg_next[s] = [None if x is None else x + lo for x in nx]
        first: dict[str, int] = {}
        for j in range(hi - 1, lo - 1, -1):
            if tr.ops[j] != "DELETE":
                first[tr.keys[j]] = j
        seg_first[s] = first

    rng = random.Random(seed)
    fs = FeatureState(H)
    cache = _Cache(capacity)
    last: dict[str, int] = {}
    rows: list[dict] = []
    for t in range(n):
        k, op = tr.keys[t], tr.ops[t]
        if op == "DELETE":
            cache.delete(k)
            last.pop(k, None)
        else:
            if t >= warm and cache.full_miss(k) and rng.random() < rate:
                s = "train" if t < a else ("val" if t < b else "test")
                lo, hi = bounds[s]
                for o in rng.sample(cache.items, min(candidates, len(cache.items))):
                    la = last[o]
                    nx = seg_next[s][la - lo] if la >= lo else seg_first[s].get(o)
                    d = None if nx is None else nx - t
                    seg_len = hi - lo
                    row = {"t": t, "segment": s, "key": o}
                    row.update(zip(FEATURE_NAMES, fs.features(o, t)))
                    row["l1"] = int(d is not None and d <= H)
                    row["l2"] = None if B is None else int(d is not None and d <= B)
                    row["l3"] = math.log(1 + (seg_len if d is None else min(d, seg_len)))
                    rows.append(row)
            cache.access(k)
            last[k] = t
        fs.observe(k, op, tr.sizes[t], tr.costs[t], t)

    counts = {}
    for s in SEGMENTS:
        rs = [r for r in rows if r["segment"] == s]
        counts[s] = {"count": len(rs),
                     "l1_pos": (sum(r["l1"] for r in rs) / len(rs)) if rs else None,
                     "l2_pos": (sum(r["l2"] for r in rs) / len(rs)) if rs and B is not None else None}
    spec = {
        "features": {"names": list(FEATURE_NAMES), "window_W": H, "missing_value": MISSING,
                     "definitions": {f.name: f.definition for f in FEATURE_SPEC}},
        "labels": {"H": H, "B": B, "B_recorded_evictions": b_count,
                   "B_over_capacity": (B / capacity) if B is not None else None,
                   "definitions": LABEL_SPEC},
        "split": {"n_requests": n, "fractions": list(SPLIT), "warm_start": warm,
                  "val_start": a, "test_start": b},
        "sampling": {"reference_cache": "LRU (object count)", "capacity": capacity,
                     "candidates": candidates, "max_train_rows": max_train_rows,
                     "training_evictions": ev, "rate": rate, "seed": seed},
        "trace_content_sha256": _digest(tr),
    }
    spec["version"] = hashlib.sha256(json.dumps(spec, sort_keys=True).encode()).hexdigest()[:12]
    spec["rows"] = counts
    return rows, spec


def main() -> None:
    from sim.runner import load_trace
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("trace")
    ap.add_argument("--frac", type=float, default=0.10)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", default="data/datasets")
    ap.add_argument("--manifest-copy", default="results/unit7/datasets",
                    help="also write the manifest here (committed; data/ is not)")
    args = ap.parse_args()
    print(write_dataset(args.trace, args.frac, args.seed, args.out, args.manifest_copy))


def write_dataset(trace_path: str, frac: float, seed: int, out_dir: str = "data/datasets",
                  manifest_copy: str = "results/unit7/datasets") -> str:
    """Build one dataset (protocol 8 capacity) and write rows + manifest; return a summary line."""
    from sim.runner import load_trace
    tr = load_trace(trace_path)
    cap = math.ceil(frac * footprint(tr))       # protocol 8
    rows, man = build(tr, cap, seed)
    name = dataset_name(trace_path, frac, seed)
    man["trace_path"] = trace_path.replace("\\", "/")
    man["capacity_frac"] = frac
    man["code_commit"] = subprocess.run(["git", "rev-parse", "--short", "HEAD"],
                                        capture_output=True, text=True).stdout.strip()
    d = os.path.join(out_dir, name)
    os.makedirs(d, exist_ok=True)
    cols = ["t", "segment", "key", *FEATURE_NAMES, "l1", "l2", "l3"]
    with gzip.open(os.path.join(d, "rows.csv.gz"), "wt", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
    for out in (d, manifest_copy):
        os.makedirs(out, exist_ok=True)
        p = os.path.join(out, "manifest.json" if out == d else f"{name}.manifest.json")
        with open(p, "w", encoding="utf-8") as f:
            json.dump(man, f, indent=2)
    return (f"{name}: version {man['version']}, rows {len(rows)} "
            f"({', '.join(f'{s} {man['rows'][s]['count']}' for s in SEGMENTS)}), "
            f"H {man['labels']['H']}, B {man['labels']['B']}, rate {man['sampling']['rate']:.4f}")


def dataset_name(trace_path: str, frac: float, seed: int) -> str:
    return f"{os.path.basename(trace_path).removesuffix('.csv')}_f{frac}_s{seed}"

if __name__ == "__main__":
    main()
