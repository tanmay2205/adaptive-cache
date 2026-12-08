import pytest

from sim.workloads.trace_format import (HEADER, Request, TraceFormatError,
                                        format_row, validate_file, write_trace)


def test_format_row_is_exact():
    r = Request(5, "-", "k1", "GET", 1, 1.0)
    assert format_row(r) == "5,-,k1,GET,1,1.000\n"


def test_round_trip_validates(tmp_path):
    p = tmp_path / "t.csv"
    n = write_trace(str(p), [Request(0, "s1", "a", "GET", 10, 2.5),
                             Request(0, "s1", "b", "SET", 3, 0.0),
                             Request(7, "-", "a", "DELETE", 0, 1.0)])
    assert n == 3
    assert validate_file(str(p)) == 3
    assert p.read_bytes().startswith((HEADER + "\n").encode())
    assert b"\r" not in p.read_bytes()


@pytest.mark.parametrize("bad_row, msg", [
    ("1,-,k,GET,1", "fields"),
    ("x,-,k,GET,1,1.000", "timestamp"),
    ("1,-,k,PUT,1,1.000", "op"),
    ("1,-,k,GET,0,1.000", "too small"),
    ("1,-,k,GET,1,1.0", "decimals"),
    ("1,,k,GET,1,1.000", "session"),
    ("1,-,k k,GET,1,1.000", "key"),
])
def test_bad_rows_rejected(tmp_path, bad_row, msg):
    p = tmp_path / "bad.csv"
    p.write_bytes((HEADER + "\n" + bad_row + "\n").encode())
    with pytest.raises(TraceFormatError, match=msg):
        validate_file(str(p))


def test_decreasing_timestamp_rejected(tmp_path):
    p = tmp_path / "bad.csv"
    p.write_bytes((HEADER + "\n5,-,a,GET,1,1.000\n4,-,b,GET,1,1.000\n").encode())
    with pytest.raises(TraceFormatError, match="previous"):
        validate_file(str(p))


def test_wrong_header_rejected(tmp_path):
    p = tmp_path / "bad.csv"
    p.write_bytes(b"ts,key\n1,a\n")
    with pytest.raises(TraceFormatError, match="header"):
        validate_file(str(p))
