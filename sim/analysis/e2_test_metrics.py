"""Test-segment model metrics for the two primary configurations (D-111 point 6:
computed only after the primaries were fixed, D-112). For each cell: refit the
primary model exactly as e2_learned does (same dataset, training rows, seed 0),
then AUC on the train, val and test segments (L3 is scored against L1, see
ml.train.evaluate; L3 is a regression, so there is no calibration). For the
GBDT primary the gain importance per feature is written too.

    python -m sim.analysis.e2_test_metrics --workers 2
"""
from __future__ import annotations

import argparse
import csv
import glob
import os
from concurrent.futures import ProcessPoolExecutor

from ml.dataset import dataset_name
from ml.features import FEATURE_NAMES
from ml.train import evaluate, fit, load

PRIMARIES = (("lr", "l3"), ("g20", "l3"))          # D-112
SIZES = (0.001, 0.01, 0.05, 0.1, 0.2, 0.4)
OUT = "results/unit8a/test_metrics.csv"
IMP = "results/unit8a/gbdt_importance.csv"


def traces() -> list[str]:
    return sorted(glob.glob("data/workloads/run1/W*_seed0.csv")) + ["data/prepared/R1_cluster45_sampled.csv"]


def wname(tp: str) -> str:
    return os.path.basename(tp).removesuffix(".csv").removesuffix("_seed0")


def cell(args) -> tuple[list[dict], list[dict]]:
    tp, frac = args
    df, _ = load(os.path.join("data/datasets", dataset_name(tp, frac, 0)))
    rows, imp = [], []
    for config, label in PRIMARIES:
        m = fit(df, label, config)
        if m is None:
            rows.append({"workload": wname(tp), "cache_size_frac": frac, "config": config,
                         "label": label, "segment": "", "no_model": 1})
            continue
        for seg in ("train", "val", "test"):
            rows.append({"workload": wname(tp), "cache_size_frac": frac, "config": config,
                         "label": label, "segment": seg, "no_model": 0, **evaluate(m, df, seg)})
        if m.kind == "gbdt":
            imp.append({"workload": wname(tp), "cache_size_frac": frac, "config": config,
                        **m.detail["importance_gain"]})
    return rows, imp


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=2)
    a = ap.parse_args(argv)
    jobs = [(tp, f) for tp in traces() for f in SIZES]
    rows, imp = [], []
    with ProcessPoolExecutor(a.workers) as ex:
        for r, i in ex.map(cell, jobs):
            rows += r
            imp += i
            print(f"{r[0]['workload']} f{r[0]['cache_size_frac']}: done", flush=True)
    cols = ["workload", "cache_size_frac", "config", "label", "segment", "no_model",
            "rows", "positive_share", "auc"]
    with open(OUT, "w", newline="\n", encoding="utf-8") as f:
        w = csv.DictWriter(f, cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    with open(IMP, "w", newline="\n", encoding="utf-8") as f:
        w = csv.DictWriter(f, ["workload", "cache_size_frac", "config", *FEATURE_NAMES])
        w.writeheader()
        w.writerows(imp)
    print(f"wrote {OUT} ({len(rows)} rows) and {IMP} ({len(imp)} rows)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
