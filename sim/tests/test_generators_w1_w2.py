import hashlib
from collections import Counter

import numpy as np

from sim.workloads import generators as G
from sim.workloads.trace_format import validate_file, write_lines


def _write(tmp_path, name, lines):
    p = tmp_path / name
    write_lines(str(p), lines)
    return p


def _sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def test_w1_same_seed_byte_identical(tmp_path):
    a = _write(tmp_path, "a.csv", G.gen_w1(0.8, seed=0, n=20_000, universe=5_000))
    b = _write(tmp_path, "b.csv", G.gen_w1(0.8, seed=0, n=20_000, universe=5_000))
    c = _write(tmp_path, "c.csv", G.gen_w1(0.8, seed=1, n=20_000, universe=5_000))
    assert _sha(a) == _sha(b)
    assert _sha(a) != _sha(c)
    assert validate_file(str(a)) == 20_000


def test_zipf_ranks_frequency_ratio():
    # P(rank0)/P(rank1) should be 2^alpha; check within sampling noise.
    rng = np.random.default_rng(123)
    r = G.zipf_ranks(rng, 1000, 1.0, 400_000)
    c = Counter(r.tolist())
    assert 1.85 < c[0] / c[1] < 2.15
    assert r.min() >= 0 and r.max() < 1000


def test_w2_uniform_and_valid(tmp_path):
    p = _write(tmp_path, "w2.csv", G.gen_w2(seed=0, n=50_000, universe=100))
    assert validate_file(str(p)) == 50_000
    keys = [line.split(",")[2] for line in p.read_text().splitlines()[1:]]
    counts = Counter(keys)
    assert len(counts) == 100
    assert max(counts.values()) < 1.3 * 500 and min(counts.values()) > 0.7 * 500
