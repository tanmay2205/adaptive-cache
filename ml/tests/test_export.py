"""ml/export.py: a model file round-trips to the same keep scores, and bad
files are refused."""
import json

import numpy as np
import pytest

from ml.export import FORMAT, _version, scorer_from_dict, to_dict
from ml.features import FEATURE_NAMES
from ml.tests.test_train import toy
from ml.train import fit

MAN = {"split": {"n_requests": 3000, "warm_start": 300, "val_start": 1500, "test_start": 2100},
       "features": {"window_W": 77}, "trace_content_sha256": "ab" * 32, "version": "v0",
       "capacity_frac": 0.1, "sampling": {"capacity": 50}}


@pytest.mark.parametrize("config", ["lr", "g20"])
@pytest.mark.parametrize("label", ["l1", "l3"])
def test_file_round_trip_gives_identical_scores(config, label):
    df = toy()
    m = fit(df, label, config)
    d = json.loads(json.dumps(to_dict(m, MAN, "toy", 8, {})))      # through JSON text
    X = df[list(FEATURE_NAMES)].to_numpy(float).copy()
    X[::7, 3] = np.nan                                              # NaN inputs follow the same path
    assert np.array_equal(scorer_from_dict(d)(X), m.scorer(X))
    assert d["format"] == FORMAT and d["type"] == ("lr" if config == "lr" else "gbdt")
    assert d["trained_on"]["time_range"] == [300, 1500] and d["switch_at"] == 1500


def _lr_file():
    return to_dict(fit(toy(), "l3", "lr"), MAN, "toy", 16, {})


def test_refuses_a_different_feature_list():
    d = _lr_file()
    d["feature_names"] = list(reversed(d["feature_names"]))
    d["version"] = _version(d)
    with pytest.raises(ValueError, match="feature list"):
        scorer_from_dict(d)


def test_refuses_edited_contents_and_unknown_format():
    d = _lr_file()
    d["lr"]["bias"] += 1.0                     # version no longer matches
    with pytest.raises(ValueError, match="version"):
        scorer_from_dict(d)
    d = _lr_file()
    d["format"] = "other/1"
    with pytest.raises(ValueError, match="format"):
        scorer_from_dict(d)
