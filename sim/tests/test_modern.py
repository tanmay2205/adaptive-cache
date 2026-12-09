"""Modern baselines on tiny traces worked out by hand, plus a differential test
against slow list-based references written from the papers' pseudocode."""
import random

import pytest

from sim.policies.classic import CLOCK
from sim.policies.modern import S3FIFO, SIEVE, TinyLFUSketch, WTinyLFU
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


def test_s3fifo_one_hit_wonders_go_to_ghost_then_main():
    # C=10: S share 1, M share 9, G 9. Keys 1-10 fill S. 11: M is under its
    # share and S is not empty -> evict from S: 1 (counter 0) -> G.
    # 1 again: ghost hit; S evicts 2 -> G; 1 enters M. 2 again: S evicts 3.
    keys = " ".join(str(i) for i in range(1, 12)) + " 1 2"
    assert outcome(S3FIFO(10), keys, 10) == ("m" * 13, ["1", "2", "3"])


def test_s3fifo_two_hits_promote_one_hit_does_not():
    fill = " ".join(str(i) for i in range(2, 11)) + " 11"
    # 1 hit twice (counter 2) -> moved to M at 11's eviction, 2 is the victim
    assert outcome(S3FIFO(10), "1 1 1 " + fill + " 1", 10) == (
        "mHH" + "m" * 10 + "H", ["2"])
    # 1 hit once (counter 1) -> evicted from S
    assert outcome(S3FIFO(10), "1 1 " + fill, 10) == ("mH" + "m" * 10, ["1"])


def s3fifo_reference(keys, cap):
    """Plain-list transcription of libCacheSim S3FIFOv0.c (find, insert,
    evict, evict_small, evict_main) with the ghost trimmed at every insert."""
    s_cap = int(cap * 0.10)
    m_cap, g_cap = cap - s_cap, int(cap * 0.90)
    S, M, G, freq, out = [], [], [], {}, []
    for k in keys:
        if k in S or k in M:
            freq[k] += 1
            out.append((True, None))
            continue
        ghost_hit = k in G
        if ghost_hit:
            G.remove(k)
        ev = None
        while len(S) + len(M) >= cap:
            if len(M) > m_cap or not S:
                while True:
                    t = M.pop(0)
                    if freq[t] >= 1:
                        M.append(t)
                        freq[t] = min(freq[t], 3) - 1
                    else:
                        ev = t
                        break
            else:
                while S:
                    t = S.pop(0)
                    if freq[t] >= 2:
                        M.append(t)
                        freq[t] = 0
                    else:
                        if g_cap >= 1:
                            while len(G) + 1 > g_cap:
                                G.pop(0)
                            G.append(t)
                        ev = t
                        break
        (M if ghost_hit else S).append(k)
        freq[k] = 0
        out.append((False, ev))
    return out


REFERENCES = {"SIEVE": (lambda cap: SIEVE(), sieve_reference, [1, 2, 5, 9]),
              "S3-FIFO": (S3FIFO, s3fifo_reference, [10, 13, 20, 37])}


@pytest.mark.parametrize("seed", range(20))
@pytest.mark.parametrize("kind", sorted(REFERENCES))
def test_fast_equals_reference(kind, seed):
    rng = random.Random(seed)
    n_keys = rng.choice([4, 12, 40, 120])
    keys = [f"k{min(int(rng.expovariate(0.15)), n_keys)}" for _ in range(600)]
    make, ref, caps = REFERENCES[kind]
    cap = rng.choice(caps)
    rec = []
    run(make_trace(keys), make(cap), cap, warmup=0, record=rec)
    assert [(h, e[0] if e else None) for _, h, e in rec] == ref(keys, cap)


@pytest.mark.parametrize("seed", range(10))
def test_s3fifo_reference_wide_keys(seed):
    # Half the requests over many keys keeps the ghost full, so ghost hits
    # happen while G is at its limit (checks the lazy ghost trim, D-062).
    rng = random.Random(seed)
    n, cap = rng.choice([30, 60, 200]), rng.choice([10, 13, 20, 37])
    keys = [f"k{rng.randrange(n) if rng.random() < 0.5 else rng.randrange(8)}"
            for _ in range(3000)]
    rec = []
    run(make_trace(keys), S3FIFO(cap), cap, warmup=0, record=rec)
    assert ([(h, e[0] if e else None) for _, h, e in rec]
            == s3fifo_reference(keys, cap))


# ---- W-TinyLFU (D-063, D-064) ------------------------------------------------

def test_sketch_doorkeeper_counts_first_access():
    sk = TinyLFUSketch(1024)
    assert sk.estimate("a") == 0
    sk.add("a")                      # only the doorkeeper
    assert sk.estimate("a") == 1
    sk.add("a")
    sk.add("a")                      # counters now 2, plus doorkeeper 1
    assert sk.estimate("a") == 3
    assert sk.estimate("b") == 0


def test_sketch_saturates_and_halves_at_sample_size():
    sk = TinyLFUSketch(2)            # sample W = 20 adds
    for _ in range(19):
        sk.add("a")                  # 1 doorkeeper + 18 raises, capped at 15
    assert sk.estimate("a") == 16
    sk.add("a")                      # 20th add: reset
    assert sk.estimate("a") == 7     # 15 // 2, doorkeeper cleared


FILL = " ".join(str(i) for i in range(1, 101))


def test_wtinylfu_tie_keeps_main_victim():
    # C=100: window 1, main 99. After 1..100 the window holds 100 and
    # probation holds 1..99. 101: candidate 100 (est 1) vs victim 1 (est 1):
    # not strictly higher -> the candidate is evicted.
    assert outcome(WTinyLFU(100), FILL + " 101", 100)[1] == ["100"]


def test_wtinylfu_more_frequent_candidate_wins():
    # 100 hit in the window (est 2) beats probation LRU 1 (est 1)
    assert outcome(WTinyLFU(100), FILL + " 100 101", 100)[1] == ["1"]


def test_wtinylfu_probation_hit_is_protected():
    # 1 hit -> protected, so main's victim is 2 (tie -> candidate 100 goes);
    # after 100 is hit too (est 2), 2 is evicted instead
    assert outcome(WTinyLFU(100), FILL + " 1 101", 100)[1] == ["100"]
    assert outcome(WTinyLFU(100), FILL + " 1 100 101", 100)[1] == ["2"]


def test_wtinylfu_protected_overflow_demotes_to_probation():
    p = WTinyLFU(100)                # protected share int(0.8 * 99) = 79
    keys = FILL + " " + " ".join(str(i) for i in range(1, 81))
    run(make_trace(keys.split()), p, 100, warmup=0)
    assert len(p._prot) == 79 and next(reversed(p._prob)) == "1"


class ExactCounts:
    """Exact frequencies, no doorkeeper, no reset: isolates the queue logic."""
    def __init__(self):
        self.c = {}

    def add(self, k):
        self.c[k] = self.c.get(k, 0) + 1

    def estimate(self, k):
        return self.c.get(k, 0)


def wtinylfu_reference(keys, cap):
    w_cap = max(1, int(cap * 0.01))
    m_cap = cap - w_cap
    p_cap = int(m_cap * 0.8)
    win, prob, prot, cnt, out = [], [], [], {}, []
    for k in keys:
        cnt[k] = cnt.get(k, 0) + 1
        if k in win or k in prob or k in prot:
            if k in win:
                win.remove(k)
                win.append(k)
            elif k in prot:
                prot.remove(k)
                prot.append(k)
            else:
                prob.remove(k)
                prot.append(k)
                while len(prot) > p_cap:
                    prob.append(prot.pop(0))
            out.append((True, None))
            continue
        ev = None
        if len(win) + len(prob) + len(prot) == cap:
            v = prob[0] if prob else prot[0]
            if len(win) >= w_cap and cnt[win[0]] > cnt[v]:
                (prob if v in prob else prot).remove(v)
                ev = v
            elif len(win) >= w_cap:
                ev = win.pop(0)
            else:
                (prob if v in prob else prot).remove(v)
                ev = v
        win.append(k)
        while len(win) > w_cap and len(prob) + len(prot) < m_cap:
            prob.append(win.pop(0))
        out.append((False, ev))
    return out


@pytest.mark.parametrize("seed", range(10))
def test_wtinylfu_queue_logic_equals_reference(seed):
    rng = random.Random(seed)
    n, cap = rng.choice([150, 300, 600]), rng.choice([100, 150, 230])
    keys = [f"k{rng.randrange(n) if rng.random() < 0.5 else rng.randrange(60)}"
            for _ in range(4000)]
    rec = []
    run(make_trace(keys), WTinyLFU(cap, sketch=ExactCounts()), cap, warmup=0,
        record=rec)
    assert ([(h, e[0] if e else None) for _, h, e in rec]
            == wtinylfu_reference(keys, cap))
