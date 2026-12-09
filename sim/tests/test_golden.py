"""The committed golden files (cache/internal/store/testdata/golden) must be
exactly what the simulator produces now, so a simulator change cannot leave
the Go golden test comparing against stale answers."""
from sim.experiments import golden


def test_committed_golden_files_are_current():
    assert golden.main(["--check"]) == 0


def test_golden_traces_contain_deletes_and_evictions():
    tr = golden.traces()
    assert set(tr) == {"g_w1", "g_w3", "g_w4", "g_w1del"}
    keys, ops = tr["g_w1del"]
    assert ops.count("DELETE") == sum(1 for i in range(golden.N) if i % 17 == 5)
    text = golden.render("g_w1", *tr["g_w1"])
    assert text.count("\nrun ") == 15 and text.endswith("end\n")
