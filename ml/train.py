"""Model training for the learned eviction policy (blueprint Phase 8, Unit 8A).

Model ladder: logistic regression (LR) and small LightGBM forests (GBDT).
Trained per dataset (trace x cache size) and per label on the TRAINING
segment rows only (protocol 13.1). L1 and L2 are binary (1 = reused soon);
L3 is ln(1 + next-use distance), fitted by regression.

Every model becomes a keep-score function for sim/policies/learned.py
(higher = keep): P(reuse) or its log-odds for L1/L2, minus the predicted log
distance for L3. Ranking is all the policy needs.

LR input transform (fixed here, before any result): x -> ln(1 + x) for
x >= 0, 0 for MISSING (-1), plus one 0/1 missing indicator per feature that
is ever MISSING in the training rows; then standardised with the training
mean and standard deviation. The transform and the coefficients are folded
into numpy, so scoring is one matrix product.

AUC and calibration (Brier score, expected calibration error with 10 equal-
width bins) are information only (blueprint Phase 8); the decision metric is
the miss ratio.
"""
from __future__ import annotations

import gzip
import json
import os
from dataclasses import dataclass, field
from typing import Callable

import lightgbm as lgb
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.metrics import brier_score_loss, roc_auc_score

from ml.features import FEATURE_NAMES, MISSING
from ml.trees import CompiledForest

LABELS = ("l1", "l2", "l3")
# GBDT ladder: 20-50 shallow trees (blueprint Phase 8).
GBDT_CONFIGS = {"g20": dict(n_estimators=20, num_leaves=7, max_depth=3),
                "g50": dict(n_estimators=50, num_leaves=15, max_depth=4)}
LR_CONFIGS = {"lr": {}}          # scikit-learn defaults (L2 penalty, strength 1)
TRAIN_SEED = 0


def load(dataset_dir: str) -> tuple[pd.DataFrame, dict]:
    with open(os.path.join(dataset_dir, "manifest.json"), encoding="utf-8") as f:
        man = json.load(f)
    with gzip.open(os.path.join(dataset_dir, "rows.csv.gz"), "rt", encoding="utf-8") as f:
        df = pd.read_csv(f, dtype={"key": str})
    return df, man


def _lr_transform(X: np.ndarray, miss_cols: np.ndarray) -> np.ndarray:
    Z = np.where(X >= 0, np.log1p(np.maximum(X, 0)), 0.0)
    return np.hstack([Z, (X[:, miss_cols] == MISSING).astype(float)])


@dataclass
class Model:
    label: str
    config: str
    scorer: Callable[[np.ndarray], np.ndarray]
    kind: str                       # "lr" or "gbdt"
    detail: dict = field(default_factory=dict)


def fit(df: pd.DataFrame, label: str, config: str) -> Model | None:
    """Fit one model on the training rows; None if the label is absent (no L2
    boundary in this cell) or has a single class."""
    tr = df[df["segment"] == "train"]
    y = tr[label]
    if y.isna().any() or len(tr) == 0:
        return None
    X = tr[list(FEATURE_NAMES)].to_numpy(float)
    y = y.to_numpy(float)
    binary = label != "l3"
    if binary and len(np.unique(y)) < 2:
        return None
    if config in LR_CONFIGS:
        miss_cols = np.where((X == MISSING).any(axis=0))[0]
        Z = _lr_transform(X, miss_cols)
        mu, sd = Z.mean(axis=0), Z.std(axis=0)
        sd[sd == 0] = 1.0
        Zs = (Z - mu) / sd
        if binary:
            m = LogisticRegression(max_iter=1000, random_state=TRAIN_SEED, **LR_CONFIGS[config]).fit(Zs, y)
            w, b = m.coef_[0], float(m.intercept_[0])
        else:
            m = Ridge(alpha=1.0).fit(Zs, y)
            w, b = -m.coef_, -float(m.intercept_)       # keep score = -predicted log distance
        w_eff = w / sd
        b_eff = b - float(mu @ w_eff)

        def score(Xc: np.ndarray, w_eff=w_eff, b_eff=b_eff, miss_cols=miss_cols) -> np.ndarray:
            return _lr_transform(Xc, miss_cols) @ w_eff + b_eff

        return Model(label, config, score, "lr", {"n_inputs": len(w_eff), "weights": w_eff,
                                                  "bias": b_eff, "missing_indicator_cols": miss_cols})
    params = dict(GBDT_CONFIGS[config], random_state=TRAIN_SEED, verbose=-1, n_jobs=1)
    if binary:
        m = lgb.LGBMClassifier(**params).fit(X, y)
        cf = CompiledForest.from_booster(m.booster_)
        score = cf.raw
    else:
        m = lgb.LGBMRegressor(**params).fit(X, y)
        cf = CompiledForest.from_booster(m.booster_)

        def score(Xc: np.ndarray, cf=cf) -> np.ndarray:
            return -cf.raw(Xc)
    gain = m.booster_.feature_importance(importance_type="gain")
    return Model(label, config, score, "gbdt",
                 {"depth": cf.depth, "nodes": len(cf.feat), "booster": m.booster_,
                  "forest": cf, "negate": not binary,
                  "importance_gain": dict(zip(FEATURE_NAMES, map(float, gain)))})


def ece(p: np.ndarray, y: np.ndarray, bins: int = 10) -> float:
    edges = np.linspace(0, 1, bins + 1)
    idx = np.clip(np.digitize(p, edges[1:-1]), 0, bins - 1)
    total = 0.0
    for b in range(bins):
        sel = idx == b
        if sel.any():
            total += sel.mean() * abs(p[sel].mean() - y[sel].mean())
    return float(total)


def evaluate(model: Model, df: pd.DataFrame, segment: str) -> dict:
    """AUC (binary labels: ranking of keep scores) and, for binary labels,
    Brier score and ECE of the sigmoid of the keep score. For L3, AUC is
    against the L1 label (reused within H), so the regression's ranking is
    comparable; no calibration."""
    s = df[df["segment"] == segment]
    if len(s) == 0:
        return {}
    k = model.scorer(s[list(FEATURE_NAMES)].to_numpy(float))
    target = model.label if model.label != "l3" else "l1"
    y = s[target].to_numpy(float)
    out = {"rows": len(s), "positive_share": float(y.mean())}
    if len(np.unique(y)) == 2:
        out["auc"] = float(roc_auc_score(y, k))
    if model.label != "l3":
        p = 1 / (1 + np.exp(-k))
        out["brier"] = float(brier_score_loss(y, p))
        out["ece"] = ece(p, y)
    return out
