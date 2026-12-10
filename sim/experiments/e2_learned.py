"""E2 learned eviction runs (Unit 8A): train a model per (trace, size, label,
config) on the dataset's training rows, then replay the trace with
sim/policies/learned.py (S3-FIFO until the end of the training segment, D-110).

Phases:
  val   replay stops at the test start; the validation window [val_start,
        test_start) is scored. Used only to choose the primary configurations
        (protocol 13.4, P3). The test segment is never replayed.
  test  full replay; the test window [test_start, n) is the scored window
        (13.1); the post-model window [model_start, n) is reported too (9).

A cell whose label does not exist (no L2 boundary, D-107) has no model; the
policy is then the no-model fallback S3-FIFO for the whole run (protocol B4)
and the rows say no_model=1.

One CSV per job under --out-dir, so an interrupted sweep resumes by skipping
finished jobs. Rows follow the Results CSV; seed is the policy seed (10).

    python -m sim.experiments.e2_learned --phase val --out-dir results/unit8a/e2_val \
        --traces T... --sizes 0.001 ... --labels l1 l2 l3 --configs lr g20 g50 \
        --ks 8 16 32 64 --seeds 1
"""
from __future__ import annotations

import argparse
import csv
import itertools
import os
import time
from concurrent.futures import ProcessPoolExecutor, as_completed

from ml.dataset import dataset_name, split_points
from ml.train import evaluate, fit, load
from sim.experiments.e2_baselines import window_counts
from sim.experiments.mrc import HEADER, workload_name
from sim.policies.learned import Learned
from sim.runner import Trace, capacity_for, load_trace, run

METRICS_HEADER = ["workload", "cache_size_frac", "label", "config", "segment", "rows",
                  "positive_share", "auc", "brier", "ece", "model_detail"]


def job_name(trace_path: str, frac: float, label: str, config: str) -> str:
    return f"{workload_name(trace_path)}__f{frac}__{label}__{config}"


def run_job(trace_path: str, frac: float, label: str, config: str, ks: list[int],
            seeds: list[int], phase: str, out_dir: str, datasets: str) -> str:
    t0 = time.time()
    tr = load_trace(trace_path)
    n = len(tr)
    a, b = split_points(n)
    df, man = load(os.path.join(datasets, dataset_name(trace_path, frac, 0)))
    cap = capacity_for(tr, frac)
    assert cap == man["sampling"]["capacity"], (cap, man["sampling"]["capacity"])
    window = man["features"]["window_W"]
    model = fit(df, label, config)
    name = workload_name(trace_path)
    end = b if phase == "val" else n
    replay = tr if end == n else Trace(tr.keys[:end], tr.ops[:end], tr.sizes[:end], tr.costs[:end])
    windows = [("val", a, b)] if phase == "val" else [("test", b, n), ("val", a, b)]
    rows = []
    for K, seed in itertools.product(ks, seeds):
        scorer = model.scorer if model else (lambda X: X[:, 0])
        pol = Learned(replay, cap, scorer, K=K, seed=seed,
                      switch_at=a if model else end + 1, window=window,
                      name=f"Learned-{config}-{label}-K{K}")
        rec: list = []
        run(replay, pol, cap, warmup=a / end, record=rec)
        wins = list(windows)
        if phase == "test" and pol.model_start is not None:
            wins.append(("post_model", pol.model_start, n))
        for wname, lo, hi in wins:
            req, hits = window_counts(rec, lo, hi)
            rows.append({
                "experiment_id": f"E2-U8A-learned-{phase}", "workload": name, "policy": pol.name,
                "cache_size_frac": frac, "seed": seed,
                "hit_ratio": f"{hits / req:.6f}", "byte_hit_ratio": f"{hits / req:.6f}",
                "notes": f"window={wname};start={lo};end={hi};capacity={cap};requests={req};"
                         f"hits={hits};model_start={pol.model_start};decisions={pol.decisions};"
                         f"no_model={int(model is None)};dataset={man['version']}",
            })
    os.makedirs(out_dir, exist_ok=True)
    jn = job_name(trace_path, frac, label, config)
    tmp = os.path.join(out_dir, jn + ".csv.tmp")
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        w = csv.DictWriter(f, HEADER, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    if model is not None and phase == "val":
        detail = {k: v for k, v in model.detail.items() if k in ("depth", "nodes", "n_inputs")}
        with open(os.path.join(out_dir, jn + ".metrics.csv"), "w", encoding="utf-8", newline="\n") as f:
            w = csv.DictWriter(f, METRICS_HEADER, lineterminator="\n")
            w.writeheader()
            for seg in ("train", "val"):           # never the test segment before selection (P3)
                m = evaluate(model, df, seg)
                w.writerow({"workload": name, "cache_size_frac": frac, "label": label,
                            "config": config, "segment": seg, **m, "model_detail": detail})
    os.replace(tmp, os.path.join(out_dir, jn + ".csv"))
    return f"{jn}: {len(rows)} rows, no_model={int(model is None)}, {time.time() - t0:.0f}s"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--phase", choices=("val", "test"), required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--traces", nargs="+", required=True)
    ap.add_argument("--sizes", nargs="+", type=float, required=True)
    ap.add_argument("--labels", nargs="+", required=True)
    ap.add_argument("--configs", nargs="+", required=True)
    ap.add_argument("--ks", nargs="+", type=int, required=True)
    ap.add_argument("--seeds", nargs="+", type=int, required=True)
    ap.add_argument("--datasets", default="data/datasets")
    ap.add_argument("--workers", type=int, default=6)
    a = ap.parse_args(argv)
    jobs = [(tp, f, lab, cfg) for tp in a.traces for f in a.sizes for lab in a.labels
            for cfg in a.configs
            if not os.path.exists(os.path.join(a.out_dir, job_name(tp, f, lab, cfg) + ".csv"))]
    print(f"jobs to run: {len(jobs)}", flush=True)
    t0 = time.time()
    with ProcessPoolExecutor(a.workers) as ex:
        futs = [ex.submit(run_job, tp, f, lab, cfg, a.ks, a.seeds, a.phase, a.out_dir, a.datasets)
                for tp, f, lab, cfg in jobs]
        for fu in as_completed(futs):
            print(fu.result(), flush=True)
    print(f"done in {time.time() - t0:.0f}s", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
