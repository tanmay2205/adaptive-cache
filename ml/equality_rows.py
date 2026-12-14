"""Write the Python side of the Go-vs-Python prediction equality test
(blueprint Phase 8: "the Go prediction equals the Python prediction on 10,000
sample rows"; Unit 8B).

For every model file in results/unit8b/models: 10,000 rows drawn at random
(seed 0) from the test segment of the model's own dataset, plus, for tree
models, 200 rows where one feature is set exactly to a split threshold (the
"<=" edge). Each row is written with the Python keep score (repr, 17
significant digits) to cache/internal/model/testdata/equality/<model>.csv.gz.

    python -m ml.equality_rows
"""
from __future__ import annotations

import glob
import gzip
import os

import numpy as np

from ml.dataset import dataset_name
from ml.export import CELLS, load_model
from ml.features import FEATURE_NAMES
from ml.train import load

MODELS = "results/unit8b/models"
OUT = "cache/internal/model/testdata/equality"
N, EDGE = 10_000, 200


def rows_for(d: dict) -> np.ndarray:
    tp = dict((name, p) for p, name in CELLS)[d["trained_on"]["trace"]]
    df, _ = load(os.path.join("data/datasets", dataset_name(tp, d["trained_on"]["capacity_frac"], 0)))
    X = df[df["segment"] == "test"][list(FEATURE_NAMES)].to_numpy(float)
    rng = np.random.default_rng(0)
    X = X[rng.choice(len(X), size=N, replace=False)].copy()
    if d["type"] == "gbdt":
        t = d["trees"]
        splits = [i for i, leaf in enumerate(t["leaf"]) if not leaf]
        E = X[rng.choice(N, size=EDGE)].copy()
        for r, i in zip(E, rng.choice(splits, size=EDGE)):
            r[t["feature"][i]] = t["threshold"][i]
        X = np.vstack([X, E])
    return X


def main() -> int:
    os.makedirs(OUT, exist_ok=True)
    for p in sorted(glob.glob(os.path.join(MODELS, "*.json"))):
        scorer, d = load_model(p)
        X = rows_for(d)
        s = scorer(X)
        name = os.path.basename(p).removesuffix(".json")
        with gzip.open(os.path.join(OUT, name + ".csv.gz"), "wt", encoding="utf-8", newline="\n") as f:
            f.write(",".join(FEATURE_NAMES) + ",score\n")
            for row, v in zip(X, s):
                f.write(",".join(repr(float(x)) for x in row) + f",{float(v)!r}\n")
        print(f"{name}: {len(X)} rows (version {d['version']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
