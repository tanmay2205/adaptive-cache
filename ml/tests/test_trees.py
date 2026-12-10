"""ml/trees.py: compiled LightGBM forest equals LightGBM's own raw score."""
import lightgbm as lgb
import numpy as np
import pytest

from ml.trees import CompiledForest


@pytest.mark.parametrize("objective", ["binary", "regression"])
def test_equals_lightgbm_raw_score(objective):
    rng = np.random.default_rng(3)
    X = rng.normal(size=(4000, 12))
    X[rng.random(X.shape) < 0.2] = -1.0          # MISSING values are ordinary numbers here
    X[:, 3] = rng.integers(0, 5, size=4000)       # repeated values hit thresholds exactly
    y = (X[:, 0] + X[:, 3] > 1).astype(float) if objective == "binary" else X[:, 0] * 2 + X[:, 3]
    params = dict(n_estimators=40, num_leaves=15, min_child_samples=5, verbose=-1)
    model = (lgb.LGBMClassifier(**params) if objective == "binary" else lgb.LGBMRegressor(**params)).fit(X, y)
    cf = CompiledForest.from_booster(model.booster_)
    Xt = rng.normal(size=(10000, 12))
    Xt[:, 3] = rng.integers(0, 5, size=10000)
    Xt[rng.random(Xt.shape) < 0.2] = -1.0
    ref = model.booster_.predict(Xt, raw_score=True)
    assert np.allclose(cf.raw(Xt), ref, rtol=0, atol=1e-9)


def test_single_leaf_trees():
    X = np.zeros((50, 12))
    y = np.r_[np.zeros(25), np.ones(25)]
    m = lgb.LGBMClassifier(n_estimators=3, verbose=-1, min_child_samples=100).fit(X, y)
    cf = CompiledForest.from_booster(m.booster_)
    assert np.allclose(cf.raw(X[:5]), m.booster_.predict(X[:5], raw_score=True), atol=1e-12)
