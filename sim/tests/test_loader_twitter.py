import os

import pytest

from sim.workloads.loaders import twitter as T
from sim.workloads.trace_format import validate_file

FIX = os.path.join(os.path.dirname(__file__), "fixtures", "twitter_sample.txt")


def test_fixture_converts_and_passes_schema(tmp_path):
    out = tmp_path / "r1.csv"
    with open(FIX, encoding="utf-8", newline="") as f:
        assert T.convert(f, str(out)) == 5
    assert validate_file(str(out)) == 5
    rows = out.read_bytes().decode().splitlines()[1:]
    assert rows[0] == "0,c7,keyA,GET,110,1.000"
    assert rows[1] == "0,c7,keyB,SET,12,1.000"
    assert rows[3] == "2000,c8,key%20C,DELETE,5,1.000"
    assert rows[4].split(",")[3] == "SET"


def test_unknown_op_and_bad_width_rejected():
    with pytest.raises(T.LoaderError, match="unknown operation"):
        list(T.convert_lines(["0,k,1,1,1,flush,0"]))
    with pytest.raises(T.LoaderError, match="fields"):
        list(T.convert_lines(["0,k,1,1,get,0"]))


def test_backwards_time_rejected():
    with pytest.raises(T.LoaderError, match="backwards"):
        list(T.convert_lines(["5,k,1,1,1,get,0", "4,k,1,1,1,get,0"]))
