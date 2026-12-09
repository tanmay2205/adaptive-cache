"""Parser for libCacheSim cachesim output lines (format seen in a trial run,
D-058)."""
from sim.experiments.xcheck import parse


def test_parse_lines(tmp_path):
    p = tmp_path / "out.txt"
    p.write_bytes(
        b"\x1b[32m[INFO]  noise line\n"
        b"W1_zipf_a1.0.csv FIFO cache size    34241, 2000000 req, "
        b"miss ratio 0.3488\n"
        b"W1_zipf_a1.0.csv Clock cache size    34241, 2000000 req, "
        b"miss ratio 0.3088\n"
        b"W3_loop.oracleGeneral Belady cache size     2248, 2000000 req, "
        b"miss ratio 0.9200\n"
        b"W3_loop.csv S3FIFO cache size 2248, 2000000 req, miss ratio 0.5\n")
    got = parse(str(p))
    assert got == {("W1_zipf_a1.0", "FIFO", 34241): 0.3488,
                   ("W1_zipf_a1.0", "CLOCK", 34241): 0.3088,
                   ("W3_loop", "OPT", 2248): 0.92}


def test_parse_modern_names(tmp_path):
    p = tmp_path / "out.txt"
    p.write_text(
        "W1_zipf_a1.0.csv Sieve cache size     3425, 2000000 req, "
        "miss ratio 0.4190\n"
        "W1_zipf_a1.0.csv S3FIFOv0-0.1000-2 cache size     3425, 2000000 "
        "req, miss ratio 0.4134\n"
        "W1_zipf_a1.0.csv WTinyLFU-w0.01-SLRU cache size     3425, 2000000 "
        "req, miss ratio 0.4128\n")
    assert parse(str(p)) == {("W1_zipf_a1.0", "SIEVE", 3425): 0.419,
                             ("W1_zipf_a1.0", "S3-FIFO", 3425): 0.4134,
                             ("W1_zipf_a1.0", "W-TinyLFU", 3425): 0.4128}
