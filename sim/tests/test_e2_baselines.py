"""e2_baselines: window counting and a small end-to-end run."""
from sim.experiments.e2_baselines import run_trace, window_counts


def test_window_counts():
    rec = [(5, True, ()), (6, False, ()), (7, True, ()), (9, True, ())]
    assert window_counts(rec, 6, 9) == (2, 1)
    assert window_counts(rec, 0, 100) == (4, 3)


def test_run_trace_small(tmp_path):
    p = tmp_path / "T_seed0.csv"
    lines = ["timestamp_ms,session_id,key,op,size_bytes,miss_cost_ms"]
    lines += [f"{i},-,k{(i * 7) % 40},GET,1,1.000" for i in range(2000)]
    p.write_text("\n".join(lines) + "\n", newline="\n")
    rows = run_trace(str(p))
    assert len(rows) == 6 * 8 * 2          # sizes x (7 heuristics + OPT) x windows
    val = [r for r in rows if "window=val" in r["notes"]]
    assert all("start=1000;end=1400" in r["notes"] for r in val)
    test = [r for r in rows if "window=test" in r["notes"]]
    assert all("requests=600" in r["notes"] for r in test)
