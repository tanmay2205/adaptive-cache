"""Runner and FIFO tests on tiny traces whose answers are worked out by hand."""
import pytest

from sim.policies.fifo import FIFO
from sim.runner import capacity_for, footprint, make_trace, run


def test_fifo_abaca_capacity2():
    # A miss, B miss, A hit, C miss (evicts A, the oldest), A miss (evicts B)
    rec = []
    r = run(make_trace("A B A C A".split()), FIFO(), 2, warmup=0, record=rec)
    assert (r.requests, r.hits) == (5, 1)
    assert [h for _, h, _ in rec] == [False, False, True, False, False]
    assert [e for _, _, e in rec] == [(), (), (), ("A",), ("B",)]
    assert r.miss_ratio == pytest.approx(0.8)


def test_warmup_not_counted():
    # 10 requests, warm-up 0.3 -> indexes 0,1,2 not counted
    tr = make_trace("A B A B A B A B A B".split())
    r = run(tr, FIFO(), 2, warmup=0.3)
    assert (r.requests, r.hits) == (7, 7)


def test_warmup_floor():
    # floor(0.1 * 15) = 1 request skipped
    r = run(make_trace(["A"] * 15), FIFO(), 1)
    assert r.requests == 14


def test_delete_removes_and_is_not_counted():
    tr = make_trace(["A", "A", "B"], ops=["GET", "DELETE", "GET"])
    r = run(tr, FIFO(), 1, warmup=0)
    assert r.requests == 2 and r.hits == 0 and r.evictions == 0


def test_byte_mode_and_too_large_object():
    # capacity 10 bytes: A(6) miss, B(5) miss evicts A, X(11) never admitted,
    # B hit
    tr = make_trace(["A", "B", "X", "B"], sizes=[6, 5, 11, 5])
    r = run(tr, FIFO(), 10, mode="bytes", warmup=0)
    assert (r.hits, r.evictions) == (1, 1)
    assert r.bytes_requested == 27 and r.bytes_hit == 5
    assert r.byte_miss_ratio == pytest.approx(22 / 27)


def test_objects_mode_ignores_size():
    tr = make_trace(["A", "B", "A"], sizes=[100, 100, 100])
    assert run(tr, FIFO(), 2, warmup=0).hits == 1


def test_footprint_and_capacity_round_up():
    tr = make_trace(["A", "B", "A", "C"], sizes=[4, 2, 9, 1])
    assert footprint(tr) == 3
    assert footprint(tr, "bytes") == 7          # sizes at first request
    assert capacity_for(tr, 0.5) == 2           # ceil(1.5)
    assert capacity_for(tr, 0.001) == 1


def test_bad_arguments():
    with pytest.raises(ValueError):
        run(make_trace(["A"]), FIFO(), 0)
    with pytest.raises(ValueError):
        run(make_trace(["A"]), FIFO(), 1, mode="pages")
