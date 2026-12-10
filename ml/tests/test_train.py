"""ml/train.py: models fit on training rows only and give sensible keep scores."""
import numpy as np
import pandas as pd
import pytest

from ml.features import FEATURE_NAMES, MISSING
from ml.train import GBDT_CONFIGS, LR_CONFIGS, ece, evaluate, fit


def toy(n=3000, seed=0):
    rng = np.random.default_rng(seed)
    X = rng.exponential(50, size=(n, len(FEATURE_NAMES)))
    X[rng.random(X.shape) < 0.2] = MISSING
    since = X[:, FEATURE_NAMES.index("since_last")]
    l1 = ((since >= 0) & (since < 40)).astype(float)
    df = pd.DataFrame(X, columns=list(FEATURE_NAMES))
    df["segment"] = np.where(np.arange(n) < n // 2, "train", np.where(np.arange(n) < 0.7 * n, "val", "test"))
    df["l1"] = l1
    df["l2"] = l1
    df["l3"] = np.log1p(np.where(l1 == 1, 5, 500)).astype(float)
    return df


@pytest.mark.parametrize("config", list(LR_CONFIGS) + list(GBDT_CONFIGS))
@pytest.mark.parametrize("label", ["l1", "l3"])
def test_learns_the_toy_rule(config, label):
    df = toy()
    m = fit(df, label, config)
    assert evaluate(m, df, "val")["auc"] > 0.9


def test_training_uses_only_training_rows():
    df = toy()
    a = fit(df, "l1", "g20")
    df2 = df.copy()
    df2.loc[df2["segment"] != "train", "l1"] = 1 - df2.loc[df2["segment"] != "train", "l1"]
    b = fit(df2, "l1", "g20")
    X = df[list(FEATURE_NAMES)].to_numpy(float)
    assert np.array_equal(a.scorer(X), b.scorer(X))


def test_missing_label_gives_no_model():
    df = toy()
    df["l2"] = np.nan
    assert fit(df, "l2", "lr") is None


def test_lr_scorer_matches_sklearn_decision_function():
    """Folding the scaler into the coefficients keeps the ranking (and value)."""
    from sklearn.linear_model import LogisticRegression
    from ml.train import _lr_transform
    df = toy()
    m = fit(df, "l1", "lr")
    tr = df[df.segment == "train"]
    X = tr[list(FEATURE_NAMES)].to_numpy(float)
    miss = np.where((X == MISSING).any(axis=0))[0]
    Z = _lr_transform(X, miss)
    mu, sd = Z.mean(0), Z.std(0)
    sd[sd == 0] = 1
    ref = LogisticRegression(max_iter=1000, random_state=0).fit((Z - mu) / sd, tr.l1)
    assert np.allclose(m.scorer(X), ref.decision_function((Z - mu) / sd), atol=1e-8)


def test_ece_perfect_and_bad():
    y = np.array([0, 1] * 50, dtype=float)
    assert ece(np.full(100, 0.5), y) == pytest.approx(0.0)
    assert ece(np.where(y == 1, 0.05, 0.95), y) == pytest.approx(0.95)
