"""LRU, LFU and CLOCK on tiny traces whose answers are worked out by hand."""
from sim.policies.classic import CLOCK, LFU, LRU
from sim.policies.fifo import FIFO
from sim.runner import make_trace, run


def outcome(policy, keys, cap, ops=None):
    rec = []
    run(make_trace(keys.split(), ops=ops), policy, cap, warmup=0, record=rec)
    hits = "".join("H" if h else "m" for _, h, _ in rec)
    evicted = [e[0] for _, _, e in rec if e]
    return hits, evicted


def test_lru_abaca():
    # A m, B m, A H (A most recent), C m evicts B, A H
    assert outcome(LRU(), "A B A C A", 2) == ("mmHmH", ["B"])


def test_lru_vs_fifo_differ():
    # FIFO evicts A at C, so the last A misses
    assert outcome(FIFO(), "A B A C A", 2) == ("mmHmm", ["A", "B"])


def test_lfu_frequency_wins():
    # A twice (count 2), B once; C evicts B (lowest count); then B misses and
    # evicts C (count 1, A has 2)
    assert outcome(LFU(), "A A B C B", 2) == ("mHmmm", ["B", "C"])


def test_lfu_tie_goes_to_least_recently_used():
    # A,B both count 2; B used more recently -> C evicts A
    assert outcome(LFU(), "A B A B C", 2) == ("mmHHm", ["A"])


def test_lfu_tie_after_hits_uses_recency_not_insertion():
    # A inserted first, then A hit (count 2), B inserted, B hit (count 2),
    # A hit (count 3), C evicts B (count 2)
    assert outcome(LFU(), "A A B B A C", 2) == ("mHmHHm", ["B"])


def test_lfu_delete_then_victim():
    # A count 2, B count 1, delete B -> only A; C inserted; D evicts C (count 1)
    keys = "A A B B C D"
    ops = ["GET", "GET", "GET", "DELETE", "GET", "GET"]
    assert outcome(LFU(), keys, 2, ops) == ("mHmmm", ["C"])


def test_clock_second_chance():
    # cap 2: A m, B m, A H (A bit 1). C m: hand at A, bit 1 -> clear, pass;
    # B bit 0 -> evict B. A was passed (moved behind the hand) before C was
    # added, so from the hand the order is A(0), C(0). A H sets A=1.
    # D m: A bit 1 -> clear, pass; C bit 0 -> evict C.
    assert outcome(CLOCK(), "A B A C A D", 2) == ("mmHmHm", ["B", "C"])


def test_clock_all_bits_set_degrades_to_fifo():
    # A m, B m, A H, B H (both bits 1). C: A cleared+moved, B cleared+moved,
    # A bit 0 -> evict A
    assert outcome(CLOCK(), "A B A B C", 2) == ("mmHHm", ["A"])


def test_policies_never_exceed_capacity_on_random_trace():
    import random
    rng = random.Random(1)
    keys = [f"k{rng.randrange(50)}" for _ in range(2000)]
    for p in (FIFO(), LRU(), LFU(), CLOCK()):
        r = run(make_trace(keys), p, 10, warmup=0)
        assert r.requests == 2000
        # every miss after the cache is full evicts exactly one key
        assert r.evictions == (r.requests - r.hits) - 10
