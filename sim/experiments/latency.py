"""Baseline latency experiment through the full server path (blueprint Phase 6
"Baseline experiments"; Unit 6 inc 5).

    python -m sim.experiments.latency --traces A.csv B.csv C.csv \
        --out results/unit6/latency_raw.csv

For each trace x policy x repetition: a fresh node (16 shards, object-count
capacity at 10% of the trace's footprint) in front of the slow backend
(cost classes 5, 20, 100 ms, jitter +-10%, D-084), driven by `loadgen -mode
open` at a fixed rate over the first LIMIT requests of the trace (warm-up 10%
of those). One run at a time, so runs do not compete for CPU with each other;
load generator, node and backend still share the machine (noted in results).
Settings are fixed before any run (D-089).
"""
from __future__ import annotations

import argparse
import csv
import os
import subprocess
import sys
import tempfile
import time

from sim.experiments.agreement import SHARDS, build, free_port, start, start_node, stop

POLICIES = ("LRU", "LFU", "SIEVE", "S3-FIFO")   # blueprint Phase 6 list
FRAC = 0.10
LIMIT = 200_000
RATE = 2000          # requests per second, open loop
WORKERS = 512        # >= rate x worst latency (2000 x 0.11 s = 220), Little's law
REPS = 5
DELAYS = "5ms,20ms,100ms"
JITTER = "0.1"


def run(traces: list[str], out: str, reps: int, policies, rate: float, limit: int) -> None:
    bin_dir = tempfile.mkdtemp(prefix="latency-bin-")
    exe = build(bin_dir)
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    log_path = out + ".log"
    # Resume: runs already in `out` are skipped (a run that failed wrote no row).
    done = set()
    if os.path.exists(out):
        for r in csv.DictReader(open(out, encoding="utf-8")):
            rep = int(r["notes"].split("rep=")[1].split(";")[0])
            done.add((rep, r["workload"], r["policy"]))
    print(f"{len(done)} runs already done, skipped", flush=True)
    with open(log_path, "a", encoding="utf-8") as log:
        bport = free_port()
        backend = start([exe["backend"], "-addr", f"127.0.0.1:{bport}", "-delays", DELAYS,
                         "-jitter", JITTER], f"http://127.0.0.1:{bport}/stats", log)
        try:
            for rep in range(1, reps + 1):          # repetition outermost: drift spreads evenly
                for tp in traces:
                    name = os.path.basename(tp).removesuffix(".csv")
                    cap = capacity_prefix(tp, FRAC, limit)
                    for pol in policies:
                        if (rep, name, pol) in done:
                            continue
                        nport, node = start_node(exe, bport, pol, cap, log)
                        t0 = time.time()
                        try:
                            subprocess.run([exe["loadgen"], "-node", f"http://127.0.0.1:{nport}",
                                            "-trace", tp, "-mode", "open", "-rate", str(rate),
                                            "-workers", str(WORKERS), "-limit", str(limit),
                                            "-warmup", "0.1", "-experiment", "LAT6",
                                            "-workload", name, "-policy", pol, "-frac", str(FRAC),
                                            "-out", out,
                                            "-notes", f"rep={rep};capacity={cap};shards={SHARDS};"
                                                      f"delays={DELAYS};jitter={JITTER};limit={limit}"],
                                           check=True, stdout=log, stderr=subprocess.STDOUT)
                        finally:
                            stop(node)
                        print(f"rep {rep} {name} {pol}: {time.time() - t0:.0f}s", flush=True)
        finally:
            stop(backend)


def capacity_prefix(trace_path: str, frac: float, limit: int) -> int:
    """Capacity = ceil(frac x unique objects in the first `limit` requests)."""
    from sim.runner import capacity_for, load_trace, Trace
    tr = load_trace(trace_path)
    n = min(limit, len(tr))
    pre = Trace(tr.keys[:n], tr.ops[:n], tr.sizes[:n], tr.costs[:n])
    return capacity_for(pre, frac)


def summarise(raw: str, out: str) -> None:
    """Median, min and max over repetitions per trace x policy (protocol 10)."""
    import statistics
    cols = ["hit_ratio", "p50", "p95", "p99", "throughput", "cpu_pct", "mem_mb"]
    groups: dict[tuple, list[dict]] = {}
    for r in csv.DictReader(open(raw, encoding="utf-8")):
        groups.setdefault((r["workload"], r["policy"]), []).append(r)
    with open(out, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["workload", "policy", "reps"] + [f"{c}_{s}" for c in cols for s in ("median", "min", "max")])
        for (wl, pol), rows in sorted(groups.items()):
            line = [wl, pol, len(rows)]
            for c in cols:
                v = [float(r[c]) for r in rows]
                line += [f"{statistics.median(v):.4f}", f"{min(v):.4f}", f"{max(v):.4f}"]
            w.writerow(line)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--traces", nargs="+")
    ap.add_argument("--out", required=True)
    ap.add_argument("--reps", type=int, default=REPS)
    ap.add_argument("--policies", nargs="+", default=list(POLICIES))
    ap.add_argument("--rate", type=float, default=RATE)
    ap.add_argument("--limit", type=int, default=LIMIT)
    ap.add_argument("--summarise", metavar="SUMMARY_CSV")
    a = ap.parse_args(argv)
    if a.summarise:
        summarise(a.out, a.summarise)
        return 0
    run(a.traces, a.out, a.reps, a.policies, a.rate, a.limit)
    return 0


if __name__ == "__main__":
    sys.exit(main())
