import os

import pytest

from sim.workloads.loaders import block as B
from sim.workloads.loaders.twitter import LoaderError
from sim.workloads.trace_format import validate_file, write_lines

FX = os.path.join(os.path.dirname(__file__), "fixtures")


def _read(name):
    with open(os.path.join(FX, name), encoding="utf-8", newline="") as f:
        return f.read().splitlines()


def test_block_split():
    assert list(B._blocks(0, 4096)) == [0]
    assert list(B._blocks(4000, 200)) == [0, 1]        # crosses a boundary
    assert list(B._blocks(8192, 1)) == [2]


def test_msr_fixture(tmp_path):
    rows = list(B.msr_lines(_read("msr_sample.csv")))
    assert rows == ["12816637200306,-,hm_0:2,GET,4096,1.000\n",
                    "12816637200307,-,hm_0:0,SET,4096,1.000\n",
                    "12816637200307,-,hm_0:1,SET,4096,1.000\n",
                    "12816637201306,-,prxy_1:0,GET,4096,1.000\n"]
    out = tmp_path / "r2.csv"
    write_lines(str(out), iter(rows))
    assert validate_file(str(out)) == 4


def test_tencent_fixture_sector_units(tmp_path):
    rows = list(B.tencent_lines(_read("tencent_sample.csv"), "sectors", "sectors"))
    # offset 16 sectors = 8192 B, size 8 sectors = 4096 B -> block 2 only
    assert rows[0] == "1538323200000,-,1063:2,GET,4096,1.000\n"
    assert rows[1] == "1538323200000,-,1063:0,SET,4096,1.000\n"
    # offset 100 sectors = 51200 B, size 16 sectors = 8192 B -> blocks 12, 13, 14
    assert [r.split(",")[2] for r in rows[2:]] == ["77:12", "77:13", "77:14"]
    out = tmp_path / "r3.csv"
    write_lines(str(out), iter(rows))
    assert validate_file(str(out)) == 5


def test_tencent_units_change_mapping():
    a = list(B.tencent_lines(_read("tencent_sample.csv"), "bytes", "bytes"))
    assert a[0].split(",")[2] == "1063:0"       # offset 16 bytes -> block 0
    with pytest.raises(LoaderError):
        list(B.tencent_lines(_read("tencent_sample.csv"), "kb", "bytes"))


def test_bad_rows_rejected():
    with pytest.raises(LoaderError, match="unknown type"):
        list(B.msr_lines(["1,h,0,Erase,0,1,1"]))
    with pytest.raises(LoaderError, match="IOType"):
        list(B.tencent_lines(["1,0,1,2,v"], "bytes", "bytes"))
    with pytest.raises(LoaderError, match="backwards"):
        list(B.tencent_lines(["5,0,1,0,v", "4,0,1,0,v"], "bytes", "bytes"))
