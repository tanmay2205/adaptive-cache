"""Headroom analysis on a hand-made results file."""
import csv

from sim.analysis.headroom import analyse, load, main

POL = ["CLOCK", "FIFO", "LFU", "LRU", "S3-FIFO", "SIEVE", "W-TinyLFU", "OPT"]


def write(path, table):
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["workload", "policy", "cache_size_frac", "hit_ratio"])
        for (wl, s), mrs in table.items():
            for p, m in zip(POL, mrs):
                w.writerow([wl, p, s, 1 - m])


def test_best_ties_alphabetical_gaps_and_room(tmp_path):
    p = tmp_path / "r.csv"
    write(p, {("W1_zipf_a1.0", 0.1): [.5, .6, .4, .4, .45, .5, .5, .2],
              ("W1_zipf_a1.0", 0.4): [.3, .3, .3, .3, .3, .25, .3, .25]})
    cells, room = analyse(load(str(p)))
    assert cells[0]["best_heuristic"] == "LFU"        # LFU = LRU tie
    assert abs(cells[0]["gap_abs"] - 0.2) < 1e-9
    assert abs(cells[0]["gap_rel"] - 1.0) < 1e-9
    assert cells[1]["best_heuristic"] == "SIEVE" and cells[1]["gap_abs"] < 1e-9
    assert abs(room["W1_zipf_a1.0"] - 0.25) < 1e-9     # mean(0.5, 0)


def test_gate_shift_when_no_room(tmp_path):
    p = tmp_path / "r.csv"
    write(p, {("W3_loop", 0.1): [.5] * 7 + [.495]})   # room 1% < 2%
    assert main(["--in", str(p), "--out-dir", str(tmp_path)]) == 0
    md = (tmp_path / "headroom.md").read_text(encoding="utf-8")
    assert "SHIFT EMPHASIS" in md
    assert (tmp_path / "headroom_heatmap.png").exists()
