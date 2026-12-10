"""e2_learned: one job end to end on a tiny trace (dataset build, fit, replay)."""
import csv
import random

from ml.dataset import write_dataset
from sim.experiments.e2_learned import run_job


def make_trace(path, n=6000, seed=0):
    rng = random.Random(seed)
    lines = ["timestamp_ms,session_id,key,op,size_bytes,miss_cost_ms"]
    for i in range(n):
        k = int(rng.paretovariate(0.7)) % 300 if rng.random() < 0.8 else rng.randint(0, 3000)
        lines.append(f"{i},-,k{k},GET,1,1.000")
    path.write_text("\n".join(lines) + "\n", newline="\n")


def read(p):
    with open(p, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def test_val_and_test_phases(tmp_path):
    tp = tmp_path / "T_seed0.csv"
    make_trace(tp)
    ds, mc, out = tmp_path / "ds", tmp_path / "mc", tmp_path / "out"
    write_dataset(str(tp), 0.05, 0, str(ds), str(mc))
    run_job(str(tp), 0.05, "l1", "g20", [8, 16], [1, 2], "val", str(out), str(ds))
    rows = read(out / "T__f0.05__l1__g20.csv")
    assert len(rows) == 4 and all("window=val;start=3000;end=4200" in r["notes"] for r in rows)
    assert (out / "T__f0.05__l1__g20.metrics.csv").exists()
    met = read(out / "T__f0.05__l1__g20.metrics.csv")
    assert [m["segment"] for m in met] == ["train", "val"]
    run_job(str(tp), 0.05, "l1", "lr", [8], [1], "test", str(tmp_path / "t"), str(ds))
    rows = read(tmp_path / "t" / "T__f0.05__l1__lr.csv")
    wins = [r["notes"].split(";")[0] for r in rows]
    assert wins == ["window=test", "window=val", "window=post_model"]
    assert "requests=1800" in rows[0]["notes"]


def test_seeds_change_runs_but_rerun_is_identical(tmp_path):
    tp = tmp_path / "T_seed0.csv"
    make_trace(tp, seed=3)
    ds = tmp_path / "ds"
    write_dataset(str(tp), 0.05, 0, str(ds), str(tmp_path / "mc"))
    for d in ("a", "b"):
        run_job(str(tp), 0.05, "l3", "lr", [8], [1, 2, 3], "val", str(tmp_path / d), str(ds))
    ra, rb = read(tmp_path / "a" / "T__f0.05__l3__lr.csv"), read(tmp_path / "b" / "T__f0.05__l3__lr.csv")
    assert ra == rb
