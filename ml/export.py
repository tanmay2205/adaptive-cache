"""Model file export and loading (blueprint Phase 8 "Export", 3.4; Unit 8B).

A model file is plain JSON. The Go loader (cache/internal/model) and the
simulator both read the same frozen file (protocol 11.2), and both refuse a
file whose feature list differs from their own.

Fields (blueprint 3.4 names first):
  type            "lr" or "gbdt"
  feature_names   the 12 feature names, in input order (ml.features.FEATURE_NAMES)
  scaler          null: the standardisation is folded into the LR weights
  lr              {weights, bias, missing_indicator_features}       (type lr)
  trees           flat arrays: feature, threshold, left, right, value, leaf,
                  default_left, nan_split, roots; plus negate     (type gbdt)
  version         first 12 hex digits of the SHA-256 of the file without "version"
  trained_on      trace, its content hash, dataset version, capacity, and the
                  training time range [warm_start, val_start) in request indices
  metrics         AUC on the train and val segments (information only)
  plus: format, label, config, K, window_W, missing_value, switch_at, code_commit.

Keep score (higher = keep):
  lr:   z = [t(x_0..x_11), 1{x_j == MISSING} for j in missing_indicator_features],
        t(x) = ln(1 + x) if x >= 0 else 0;  score = z . weights + bias
  gbdt: walk each tree from its root: go left if x[feature] <= threshold (a NaN
        input follows default_left where nan_split is true), until a leaf;
        raw = sum of leaf values; score = -raw if negate else raw.

    python -m ml.export --out results/unit8b/models
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess

import numpy as np

from ml.dataset import dataset_name
from ml.features import FEATURE_NAMES, MISSING
from ml.train import _lr_transform, evaluate, fit, load
from ml.trees import CompiledForest

FORMAT = "adaptive-cache-model/1"
PRIMARIES = (("lr", "l3", 16), ("g20", "l3", 8))                      # D-112
CELLS = (("data/prepared/R1_cluster45_sampled.csv", "R1_cluster45_sampled"),
         ("data/workloads/run1/W1_zipf_a1.0_seed0.csv", "W1_zipf_a1.0"),
         ("data/workloads/run1/W4_scan_seed0.csv", "W4_scan"))        # agreement traces (D-082)
SIZES = (0.01, 0.1, 0.4)                                               # protocol 8 system sizes
TREE_KEYS = ("feature", "threshold", "left", "right", "value", "leaf", "default_left", "nan_split", "roots")


def _version(d: dict) -> str:
    body = json.dumps({k: v for k, v in d.items() if k != "version"}, sort_keys=True)
    return hashlib.sha256(body.encode()).hexdigest()[:12]


def to_dict(model, man: dict, workload: str, K: int, metrics: dict, commit: str = "") -> dict:
    sp = man["split"]
    d = {"format": FORMAT, "type": model.kind, "label": model.label, "config": model.config,
         "feature_names": list(FEATURE_NAMES), "missing_value": MISSING, "scaler": None,
         "K": K, "window_W": man["features"]["window_W"], "switch_at": sp["val_start"],
         "trained_on": {"trace": workload, "trace_content_sha256": man["trace_content_sha256"],
                        "dataset_version": man["version"], "capacity_frac": man["capacity_frac"],
                        "capacity": man["sampling"]["capacity"], "segment": "train",
                        "time_range": [sp["warm_start"], sp["val_start"]], "n_requests": sp["n_requests"]},
         "metrics": metrics, "code_commit": commit}
    if model.kind == "lr":
        d["lr"] = {"weights": [float(x) for x in model.detail["weights"]],
                   "bias": float(model.detail["bias"]),
                   "missing_indicator_features": [int(x) for x in model.detail["missing_indicator_cols"]]}
    else:
        cf = model.detail["forest"]
        arrays = (cf.feat, cf.thr, cf.left, cf.right, cf.value, cf.leaf, cf.default_left, cf.nan_split, cf.roots)
        d["trees"] = {k: a.tolist() for k, a in zip(TREE_KEYS, arrays)}
        d["trees"]["negate"] = bool(model.detail["negate"])
    d["version"] = _version(d)
    return d


def scorer_from_dict(d: dict):
    """Rebuild the keep-score function from a model file's contents."""
    if d.get("format") != FORMAT:
        raise ValueError(f"unknown model format {d.get('format')!r}")
    if list(d["feature_names"]) != list(FEATURE_NAMES):
        raise ValueError("model feature list does not match ml.features.FEATURE_NAMES")
    if d["version"] != _version(d):
        raise ValueError("model version does not match its contents")
    if d["type"] == "lr":
        w, b = np.asarray(d["lr"]["weights"], float), float(d["lr"]["bias"])
        miss = np.asarray(d["lr"]["missing_indicator_features"], dtype=np.int64)
        if len(w) != len(FEATURE_NAMES) + len(miss):
            raise ValueError("lr weight count does not match the inputs")
        return lambda X: _lr_transform(np.asarray(X, float), miss) @ w + b
    if d["type"] == "gbdt":
        t = d["trees"]
        a = {k: np.asarray(t[k], dtype=(float if k in ("threshold", "value") else
                                        bool if k in ("leaf", "default_left", "nan_split") else np.int64))
             for k in TREE_KEYS}
        cf = CompiledForest(a["feature"], a["threshold"], a["left"], a["right"], a["value"], a["leaf"],
                            a["roots"], a["default_left"], a["nan_split"])
        sign = -1.0 if t["negate"] else 1.0
        return lambda X: sign * cf.raw(X)
    raise ValueError(f"unknown model type {d['type']!r}")


def load_model(path: str):
    with open(path, encoding="utf-8") as f:
        d = json.load(f)
    return scorer_from_dict(d), d


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="results/unit8b/models")
    a = ap.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    for tp, name in CELLS:
        for frac in SIZES:
            df, man = load(os.path.join("data/datasets", dataset_name(tp, frac, 0)))
            for config, label, K in PRIMARIES:
                m = fit(df, label, config)
                metrics = {seg: {k: v for k, v in evaluate(m, df, seg).items() if k in ("auc", "rows")}
                           for seg in ("train", "val")}
                d = to_dict(m, man, name, K, metrics, commit)
                path = os.path.join(a.out, f"{name}__f{frac}__{config}-{label}-K{K}.json")
                with open(path, "w", encoding="utf-8", newline="\n") as f:
                    json.dump(d, f, indent=1)
                scorer, _ = load_model(path)
                X = df[df["segment"] == "test"][list(FEATURE_NAMES)].to_numpy(float)[:10_000]
                diff = float(np.max(np.abs(scorer(X) - m.scorer(X))))
                print(f"{path}: version {d['version']}, max |file - trained| on 10,000 test rows = {diff:.3g}")
                if diff > 1e-9:
                    raise SystemExit(f"{path}: loaded model differs from the trained one")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
