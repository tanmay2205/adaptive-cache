"""Repeat of the leakage audit for the Unit 8A runs (protocol 13.1; blueprint
Phase 8 "repeat the leakage audit"). For every dataset used by a primary cell:

  1. training rows lie in [warm_start, val_start), so no validation or test
     request is a training row (13.1);
  2. every training L3 label looks no further than the end of the training
     segment (labels are computed inside the row's segment);
  3. the trace still has the content hash in the manifest (same digest as ml.dataset);
  4. every learned test row used this dataset version, its model started at
     no earlier than val_start (the end of the training segment, D-110) and
     before test_start, and its test window starts at test_start.

    python -m sim.analysis.e2_leakage
"""
from __future__ import annotations

import glob
import gzip
import json
import math
import os

import pandas as pd

from ml.dataset import _digest
from sim.analysis.e2_analysis import load_rows
from sim.runner import load_trace


def sha256(path: str) -> str:
    """The manifest hash is over the parsed trace (ml.dataset._digest), not the file bytes."""
    return _digest(load_trace(path))


def main() -> int:
    rows = load_rows([p for p in glob.glob("results/unit8a/e2_test/*.csv")])
    rows += load_rows([p for p in glob.glob("results/unit8a/e2_ksweep/*.csv")])
    by_cell = {}
    for r in rows:
        by_cell.setdefault((r["workload"], r["cache_size_frac"]), []).append(r)
    hashes, fails, n_rows = {}, [], 0
    for d in sorted(glob.glob("data/datasets/*_s0")):
        with open(os.path.join(d, "manifest.json"), encoding="utf-8") as f:
            man = json.load(f)
        sp = man["split"]
        w = os.path.basename(man["trace_path"]).removesuffix(".csv").removesuffix("_seed0")
        cell = (w, float(man["capacity_frac"]))
        if cell not in by_cell:
            continue
        with gzip.open(os.path.join(d, "rows.csv.gz"), "rt", encoding="utf-8") as f:
            df = pd.read_csv(f, usecols=["t", "segment", "l3"])
        tr = df[df["segment"] == "train"]
        if tr["t"].min() < sp["warm_start"] or tr["t"].max() >= sp["val_start"]:
            fails.append(f"{d}: training row outside [warm_start, val_start)")
        horizon = (sp["val_start"] - tr["t"]).to_numpy()
        dist = (tr["l3"].map(math.exp) - 1).to_numpy()
        # "no next request" rows carry ln(1 + L), L = segment length (either reading of its start)
        cap = [sp["val_start"], sp["val_start"] - sp["warm_start"]]
        tol = 1e-6 * sp["val_start"]
        bad = ~((dist <= horizon + tol) | (abs(dist - cap[0]) < tol) | (abs(dist - cap[1]) < tol))
        if bad.any():
            fails.append(f"{d}: {int(bad.sum())} training L3 labels look past the training segment")
        tp = man["trace_path"]
        if tp not in hashes:
            hashes[tp] = sha256(tp)
        if hashes[tp] != man["trace_content_sha256"]:
            fails.append(f"{d}: trace content hash differs from the manifest")
        for r in by_cell[cell]:
            n_rows += 1
            if r["dataset"] != man["version"]:
                fails.append(f"{cell} {r['policy']} seed {r['seed']}: dataset {r['dataset']} != {man['version']}")
            # model_start = first eviction the model decided, at or after the switch (val_start)
            if not sp["val_start"] <= int(r["model_start"]) < sp["test_start"]:
                fails.append(f"{cell} {r['policy']} seed {r['seed']}: model_start {r['model_start']} "
                             f"not in [val_start, test_start)")
            if r["window"] == "test" and int(r["start"]) != sp["test_start"]:
                fails.append(f"{cell} {r['policy']} seed {r['seed']}: test start {r['start']} != test_start")
        print(f"{os.path.basename(d)}: train rows {len(tr)}, max t {tr['t'].max()} < val_start {sp['val_start']}", flush=True)
    print(f"datasets checked: {len(set(by_cell))} cells; result rows checked: {n_rows}; traces hashed: {len(hashes)}")
    print(f"failures: {len(fails)}")
    for x in fails[:50]:
        print("  " + x)
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
