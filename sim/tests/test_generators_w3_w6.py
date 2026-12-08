import hashlib
from collections import Counter

import pytest

from sim.workloads import generators as G
from sim.workloads import params as P
from sim.workloads.trace_format import validate_file, write_lines


def _keys(lines):
    return [ln.split(",")[2] for ln in lines]


def test_w3_loop_length_matches_definition():
    assert G.w3_loop_len(P.N_REQUESTS, P.W3_BACKGROUND_FRACTION) == P.W3_LOOP_KEYS
    footprint = P.W3_LOOP_KEYS + P.W3_BACKGROUND_FRACTION * P.N_REQUESTS
    ratio = P.W3_LOOP_KEYS / (0.10 * footprint)
    assert 1.099 < ratio < 1.101


def test_w3_structure():
    keys = _keys(G.gen_w3(seed=0, n=10_000, loop_keys=50, bg_fraction=0.1))
    bg = [k for k in keys if k.startswith("b")]
    loop = [k for k in keys if k.startswith("L")]
    assert len(bg) == 1000 and len(set(bg)) == 1000        # one-time keys
    assert loop[:51] == [f"L{i}" for i in range(50)] + ["L0"]  # strict cycle


def test_w4_hot_then_scan():
    keys = _keys(G.gen_w4(seed=0, n=1_000, hot_keys=10, hot_run=80, scan_run=20))
    assert len(keys) == 1_000
    assert all(k.startswith("h") for k in keys[:80])
    assert keys[80:100] == [f"s{j}" for j in range(20)]
    scans = [k for k in keys if k.startswith("s")]
    assert len(scans) == len(set(scans)) == 200


def test_w5_hot_key_changes_between_phases():
    keys = _keys(G.gen_w5(seed=0, n=40_000, universe=1_000, alpha=1.0, phase=20_000))
    top1 = Counter(keys[:20_000]).most_common(1)[0][0]
    top2 = Counter(keys[20_000:]).most_common(1)[0][0]
    assert top1 != top2


def test_w6_burst_keys_only_in_window():
    keys = _keys(G.gen_w6(seed=0, n=10_000, universe=1_000, bursts=2, first=1_000,
                          gap=5_000, length=1_000, burst_keys=10, share=0.5))
    for i, k in enumerate(keys):
        if k.startswith("v0_"):
            assert 1_000 <= i < 2_000
        if k.startswith("v1_"):
            assert 6_000 <= i < 7_000
    in_w = sum(k.startswith("v0_") for k in keys[1_000:2_000])
    assert 400 < in_w < 600


@pytest.mark.parametrize("gen", [
    lambda s: G.gen_w3(seed=s, n=5_000, loop_keys=40),
    lambda s: G.gen_w4(seed=s, n=5_000, hot_keys=50, hot_run=400, scan_run=100),
    lambda s: G.gen_w5(seed=s, n=5_000, universe=500, phase=1_000),
    lambda s: G.gen_w6(seed=s, n=5_000, universe=500, first=500, gap=1_000, length=300),
])
def test_same_seed_byte_identical_and_valid(tmp_path, gen):
    paths = []
    for name, seed in (("a", 0), ("b", 0), ("c", 1)):
        p = tmp_path / f"{name}.csv"
        write_lines(str(p), gen(seed))
        paths.append(hashlib.sha256(p.read_bytes()).hexdigest())
    assert paths[0] == paths[1] != paths[2]
    assert validate_file(str(tmp_path / "a.csv")) == 5_000
