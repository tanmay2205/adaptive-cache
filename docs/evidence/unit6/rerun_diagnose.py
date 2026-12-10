"""Diagnostic for the latency rerun (D-098): which change moved R1 LFU's hit
ratio and the node's cpu_pct - the server fix or the load-generator fix?

Runs R1 LFU (latency settings, D-089) once per combination of pre-fix
(commit 2a086da) and post-fix node and loadgen binaries, and reads the node
process's OS CPU time (PowerShell TotalProcessorTime) next to the Go runtime
estimate the loadgen writes.

usage: python docs/evidence/unit6/rerun_diagnose.py BIN_OLD BIN_NEW OUT_CSV
"""
import csv
import os
import subprocess
import sys
import time

sys.path.insert(0, os.getcwd())
from sim.experiments.agreement import free_port, start, start_node, stop  # noqa: E402
from sim.experiments.latency import DELAYS, JITTER, LIMIT, RATE, WORKERS, FRAC, capacity_prefix  # noqa: E402

TRACE = "data/prepared/R1_cluster45_sampled.csv"


def os_cpu_seconds(pid: int) -> float:
    out = subprocess.run(["powershell", "-NoProfile", "-Command",
                          f"(Get-Process -Id {pid}).TotalProcessorTime.TotalSeconds"],
                         capture_output=True, text=True, check=True).stdout
    return float(out.strip())


def main(bin_old: str, bin_new: str, out: str) -> None:
    cap = capacity_prefix(TRACE, FRAC, LIMIT)
    log = open(out + ".log", "a", encoding="utf-8")
    bport = free_port()
    backend = start([os.path.join(bin_new, "backend.exe"), "-addr", f"127.0.0.1:{bport}",
                     "-delays", DELAYS, "-jitter", JITTER], f"http://127.0.0.1:{bport}/stats", log)
    try:
        for server, client in (("old", "old"), ("new", "old"), ("old", "new"), ("new", "new")):
            sdir = bin_old if server == "old" else bin_new
            cdir = bin_old if client == "old" else bin_new
            nport, node = start_node({"node": os.path.join(sdir, "node.exe")}, bport, "LFU", cap, log)
            try:
                c0, t0 = os_cpu_seconds(node.pid), time.time()
                subprocess.run([os.path.join(cdir, "loadgen.exe"), "-node", f"http://127.0.0.1:{nport}",
                                "-trace", TRACE, "-mode", "open", "-rate", str(RATE),
                                "-workers", str(WORKERS), "-limit", str(LIMIT), "-warmup", "0.1",
                                "-experiment", "DIAG", "-workload", "R1", "-policy", "LFU",
                                "-frac", str(FRAC), "-out", out,
                                "-notes", f"server={server};client={client};capacity={cap}"],
                               check=True, stdout=log, stderr=subprocess.STDOUT)
                c1, t1 = os_cpu_seconds(node.pid), time.time()
            finally:
                stop(node)
            print(f"server={server} client={client} os_cpu_pct={100 * (c1 - c0) / (t1 - t0):.1f}",
                  flush=True)
    finally:
        stop(backend)
    for r in csv.DictReader(open(out, encoding="utf-8")):
        print(r["notes"].split(";capacity")[0], "hit_ratio", r["hit_ratio"], "p50", r["p50"],
              "p95", r["p95"], "runtime_cpu_pct", r["cpu_pct"])


if __name__ == "__main__":
    main(*sys.argv[1:4])
