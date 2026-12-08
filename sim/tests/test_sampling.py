import pytest

from sim.workloads import generators as G
from sim.workloads import sampling as S
from sim.workloads.trace_format import iter_rows, validate_file, write_lines


@pytest.mark.parametrize("text, expected", [
    # Wikipedia MurmurHash "Tests" table, seed 0 (read 2026-12-08)
    ("", 0x00000000), ("test", 0xBA6BD213), ("Hello, world!", 0xC0363E43),
    ("The quick brown fox jumps over the lazy dog", 0x2E4FF723),
    # mmh3 documentation: mmh3.hash(b"foo", 0, False) == 4138058784
    ("foo", 4138058784),
])
def test_murmur_published_vectors(text, expected):
    assert S.murmur32(text) == expected


def test_max_k_consistent_with_kept():
    for key in ["a", "k1", "p17_rev", "x" * 50]:
        m = S.max_k(key)
        assert S.kept(key, m)
        if m < 24:
            assert not S.kept(key, m + 1)


def _rows(path):
    with open(path, encoding="utf-8", newline="") as f:
        return [fl for _, fl in iter_rows(f)]


@pytest.fixture
def trace(tmp_path):
    p = tmp_path / "w7.csv"
    write_lines(str(p), G.gen_w7(seed=0, n=20_000, products=2_000, active=50))
    return p


def test_choose_k_and_subset_property(tmp_path, trace):
    counts, total, _ = S.count_pass(str(trace))
    assert counts[0] == total == 20_000
    assert all(counts[i] >= counts[i + 1] for i in range(24))
    k = S.choose_k(counts, cap=5_000)
    assert counts[k] <= 5_000 and (k == 0 or counts[k - 1] > 5_000)
    a, b = tmp_path / "a.csv", tmp_path / "b.csv"
    S.write_sample(str(trace), str(a), k)
    S.write_sample(str(trace), str(b), k + 1)
    ra, rb = _rows(a), _rows(b)
    assert len(ra) == counts[k] and len(rb) == counts[k + 1]
    assert set(map(tuple, rb)) <= set(map(tuple, ra))         # halving -> subset
    validate_file(str(a))


def test_kept_object_keeps_all_requests_in_order(tmp_path, trace):
    out = tmp_path / "s.csv"
    S.write_sample(str(trace), str(out), 2)
    full, samp = _rows(trace), _rows(out)
    keys = {r[2] for r in samp}
    assert [r for r in full if r[2] in keys] == samp


def test_session_sampling_keeps_whole_sessions(tmp_path, trace):
    out = tmp_path / "s.csv"
    S.write_sample(str(trace), str(out), 2, by="session")
    full, samp = _rows(trace), _rows(out)
    sess = {r[1] for r in samp}
    assert [r for r in full if r[1] in sess] == samp


def test_prepare_manifest_and_floor(tmp_path, trace):
    man = S.prepare(str(trace), str(tmp_path / "o.csv"), cap=5_000, min_unique=10)
    assert man["k"] is not None and "rejected" not in man
    assert man["sampled_requests"] <= 5_000 and man["seed"] == 0
    man2 = S.prepare(str(trace), str(tmp_path / "o2.csv"), cap=5_000, min_unique=10**9)
    assert "floor" in man2["rejected"]
