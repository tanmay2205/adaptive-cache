"""Experiment script and plotting on a tiny trace file."""
import csv

from sim.analysis.plot_mrc import load, main as plot_main
from sim.experiments.mrc import SIZES, main as mrc_main, run_workload
from sim.workloads.trace_format import Request, write_trace


def tiny(path, n=400):
    reqs = [Request(i, "-", f"k{(i * 7) % 37 if i % 3 else i % 5}", "GET", 1,
                    1.0) for i in range(n)]
    write_trace(str(path), reqs)


def test_run_workload_rows_and_sanity(tmp_path):
    p = tmp_path / "Wx_tiny_seed0.csv"
    tiny(p)
    rows, problems = run_workload(str(p))
    assert len(rows) == len(SIZES) * 5
    assert problems == []
    assert {r["workload"] for r in rows} == {"Wx_tiny"}


def test_end_to_end(tmp_path):
    d = tmp_path / "traces"
    d.mkdir()
    tiny(d / "Wx_tiny_seed0.csv")
    out = tmp_path / "res" / "mrc.csv"
    assert mrc_main(["--trace-dir", str(d), "--out", str(out),
                     "--workers", "1"]) == 0
    with open(out, encoding="utf-8") as f:
        assert len(list(csv.DictReader(f))) == 30
    assert plot_main(["--in", str(out), "--out-dir", str(tmp_path)]) == 0
    assert (tmp_path / "mrc_Wx_tiny.png").exists()
    assert "Wx_tiny" in (tmp_path / "summary.md").read_text(encoding="utf-8")
    assert set(load(str(out))["Wx_tiny"]) == {"FIFO", "LRU", "LFU", "CLOCK",
                                              "OPT"}


def test_run_workload_all_policies(tmp_path):
    p = tmp_path / "Wx_tiny_seed0.csv"
    tiny(p)
    rows, problems = run_workload(str(p), "all")
    assert len(rows) == len(SIZES) * 8
    assert problems == []
    assert {r["policy"] for r in rows} == {"FIFO", "LRU", "LFU", "CLOCK",
                                           "SIEVE", "S3-FIFO", "W-TinyLFU",
                                           "OPT"}
    assert {r["experiment_id"] for r in rows} == {"E1-U4-all-objects"}
