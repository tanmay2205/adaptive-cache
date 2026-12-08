import hashlib
from collections import Counter

from sim.workloads import generators as G
from sim.workloads import params as P
from sim.workloads.trace_format import validate_file, write_lines

SMALL = dict(n=30_000, products=500, active=20)


def _rows(lines):
    return [ln.rstrip("\n").split(",") for ln in lines]


def test_w7_chain_probabilities():
    sess, kids = G.w7_sequence(seed=0, **SMALL)
    last = {}
    after_view = Counter()
    for s, k in zip(sess, kids):
        prev = last.get(s)
        if prev is not None and prev % 3 == 0:
            after_view["rev" if k == prev + 1 else "other"] += 1
        last[s] = k
    frac = after_view["rev"] / sum(after_view.values())
    # P(reviews follows a product view in the same session) = (1-noise)*p1
    # plus a tiny chance from noise; expected about 0.54.
    assert 0.50 < frac < 0.58


def test_w9_same_sequence_as_w7_and_sizes_per_object():
    r7 = _rows(G.gen_w7(seed=0, **SMALL))
    r9 = _rows(G.gen_w9(seed=0, **SMALL))
    assert [r[1:3] for r in r7] == [r[1:3] for r in r9]
    size_of = {}
    for r in r9:
        assert size_of.setdefault(r[2], (r[4], r[5])) == (r[4], r[5])
    sizes = [int(v[0]) for v in size_of.values()]
    assert min(sizes) >= P.W8_SIZE_MIN and max(sizes) <= P.W8_SIZE_MAX
    assert {v[1] for v in size_of.values()} <= {"1.000", "10.000", "100.000"}


def test_w8_cost_shares():
    rng = G.rng_for("W8", 0, 1)
    _, costs = G.object_sizes_costs(rng, 100_000)
    c = Counter(costs)
    assert abs(c[1.0] / 1e5 - 0.6) < 0.01 and abs(c[100.0] / 1e5 - 0.1) < 0.01


def test_w7_w8_w9_deterministic_and_valid(tmp_path):
    gens = {"w7": lambda s: G.gen_w7(seed=s, **SMALL),
            "w8": lambda s: G.gen_w8(seed=s, n=5_000, universe=2_000),
            "w9": lambda s: G.gen_w9(seed=s, **SMALL)}
    for name, g in gens.items():
        digests = []
        for tag, seed in (("a", 0), ("b", 0), ("c", 1)):
            p = tmp_path / f"{name}{tag}.csv"
            write_lines(str(p), g(seed))
            digests.append(hashlib.sha256(p.read_bytes()).hexdigest())
        assert digests[0] == digests[1] != digests[2], name
        validate_file(str(tmp_path / f"{name}a.csv"))


def test_catalogue_has_twelve_instances():
    assert len(G.catalogue()) == 12
