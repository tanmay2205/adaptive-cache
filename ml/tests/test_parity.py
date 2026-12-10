"""Tests for ml/parity.py: the comparison itself (the live node run is in
results/unit7)."""
import csv
import io

from ml.parity import PARITY_FEATURES, compare, read_telemetry
from sim.runner import Trace

HEADER = "ts_ms,node_id,session_id,key,op,hit,latency_us,size,policy_name,prefetched\n"


def tele(rows):
    return io.StringIO(HEADER + "".join(f"{i},n1,-,{k},{op},{h},5,{s},LRU,0\n"
                                        for i, (k, op, s, *hh) in enumerate(rows)
                                        for h in [hh[0] if hh else 0]))


def test_read_telemetry():
    reqs = read_telemetry(tele([("a", "GET", 10), ("b", "SET", 3)]))
    assert reqs == [("a", "GET", 10, False, False), ("b", "SET", 3, False, False)]


def test_equal_streams_match_and_miss_cost_is_excluded():
    rows = [("a", "GET", 10), ("b", "SET", 3), ("a", "GET", 10), ("b", "DELETE", 0), ("a", "GET", 10)]
    tr = Trace(tuple(k for k, _, _ in rows), tuple(op for _, op, _ in rows),
               tuple(s for _, _, s in rows), (1.0, 2.0, 3.0, 4.0, 5.0))
    res = compare(tr, read_telemetry(tele(rows)), window=2)
    assert res["mismatches"] == 0 and res["checked"] > 0
    assert "miss_cost" not in PARITY_FEATURES


def test_a_changed_size_is_caught():
    rows = [("a", "GET", 10), ("a", "GET", 10), ("a", "GET", 10)]
    tr = Trace(("a",) * 3, ("GET",) * 3, (10, 10, 10), (1.0,) * 3)
    bad = rows[:1] + [("a", "GET", 11)] + rows[2:]
    res = compare(tr, read_telemetry(tele(bad)), window=2)
    assert res["mismatches"] > 0


def test_length_or_order_difference_is_reported():
    tr = Trace(("a", "b"), ("GET", "GET"), (1, 1), (1.0, 1.0))
    res = compare(tr, read_telemetry(tele([("b", "GET", 1), ("a", "GET", 1)])), window=2)
    assert res["order_mismatches"] == 2


def test_size_difference_from_an_earlier_set_is_classified():
    # trace: SET a 9 bytes, then GET a says 8; the node serves the stored 9
    tr = Trace(("a", "a"), ("SET", "GET"), (9, 8), (1.0, 1.0))
    res = compare(tr, read_telemetry(tele([("a", "SET", 9), ("a", "GET", 9, 1)])), window=2)
    assert res["requests_size_differs"] == 1
    assert res["requests_size_differs_hit_served_stored_value"] == 1
    # a GET miss fetches the trace size, so no difference to classify
    res = compare(tr, read_telemetry(tele([("a", "SET", 9), ("a", "GET", 8, 0)])), window=2)
    assert res["requests_size_differs"] == 0
