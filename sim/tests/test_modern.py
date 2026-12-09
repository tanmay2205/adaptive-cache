"""Modern baselines on tiny traces worked out by hand, plus a differential test
against slow list-based references written from the papers' pseudocode."""
import random

import pytest

from sim.policies.classic import CLOCK
from sim.policies.modern import SIEVE
from sim.runner import make_trace, run


def outcome(policy, keys, cap, ops=None):
    rec = []
    run(make_trace(keys.split(), ops=ops), policy, cap, warmup=0, record=rec)
    hits = "".join("H" if h else "m" for _, h, _ in rec)
    evicted = [e[0] for _, _, e in rec if e]
    return hits, evicted


def test_sieve_new_key_is_first_victim():
    # tail A B C head; D: hand unset -> tail A, unvisited -> evicted
    assert outcome(SIEVE(), "A B C D", 3) == ("mmmm", ["A"])


def test_sieve_visited_key_survives_in_place():
    # A hit. D: A visited -> cleared, hand moves to B -> B evicted, hand on C.
    # Queue A C D. D hit. E: hand C unvisited -> C evicted, hand on D.
    # Queue A D E. F: D visited -> cleared, hand to E -> E evicted.
    assert outcome(SIEVE(), "A B C A D D E F", 3) == ("mmmHmHmm",
                                                      ["B", "C", "E"])


def test_sieve_differs_from_clock():
    # Same trace under CLOCK: A is moved behind D when it survives, so the
    # last miss evicts A instead of the new key E (Section 3.1, Fig. 2).
    assert outcome(CLOCK(), "A B C A D D E F", 3) == ("mmmHmHmm",
                                                      ["B", "C", "A"])


def test_sieve_hand_wraps_to_tail_after_evicting_head():
    # A, B hit. D: A, B cleared, C (head) evicted -> hand unset.
    # E: search restarts at tail A (unvisited) -> A evicted, hand on B.
    # F: B unvisited -> evicted.
    assert outcome(SIEVE(), "A B C A B D E F", 3) == ("mmmHHmmm",
                                                      ["C", "A", "B"])


def test_sieve_all_visited_full_lap():
    # A, B, C all hit; D: one full lap clears all bits and evicts tail A.
    assert outcome(SIEVE(), "A B C A B C D", 3) == ("mmmHHHm", ["A"])


def test_sieve_delete_of_hand_key_passes_hand_on():
    # After D the hand is on C. DELETE C passes it to D. E fills the free slot.
    # F: hand D unvisited -> D evicted (not A, which a reset to the tail
    # would pick).
    ops = ["GET"] * 5 + ["DELETE", "GET", "GET"]
    assert outcome(SIEVE(), "A B C A D C E F", 3, ops) == ("mmmHmmm",
                                                           ["B", "D"])


def sieve_reference(keys, cap):
    """Algorithm 1 of [SIEVE] on a plain list (index 0 = tail)."""
    cache, vis, hand, out = [], {}, None, []
    for k in keys:
        if k in cache:
            vis[k] = True
            out.append((True, None))
            continue
        ev = None
        if len(cache) == cap:
            o = hand if hand is not None else cache[0]
            while vis[o]:
                vis[o] = False
                i = cache.index(o)
                o = cache[i + 1] if i + 1 < len(cache) else cache[0]
            i = cache.index(o)
            hand = cache[i + 1] if i + 1 < len(cache) else None
            cache.remove(o)
            ev = o
        cache.append(k)
        vis[k] = False
        out.append((False, ev))
    return out


REFERENCES = {"SIEVE": (SIEVE, sieve_reference)}


@pytest.mark.parametrize("seed", range(12))
@pytest.mark.parametrize("kind", sorted(REFERENCES))
def test_fast_equals_reference(kind, seed):
    rng = random.Random(seed)
    n_keys = rng.choice([4, 12, 40])
    keys = [f"k{min(int(rng.expovariate(0.15)), n_keys)}" for _ in range(600)]
    cap = rng.choice([1, 2, 5, 9])
    cls, ref = REFERENCES[kind]
    rec = []
    run(make_trace(keys), cls(), cap, warmup=0, record=rec)
    assert [(h, e[0] if e else None) for _, h, e in rec] == ref(keys, cap)
