"""Simulator hit ratio on the same prefix and capacity as each latency cell
(D-089 settings), next to the server's median from the open-loop runs.
Open loop sends up to hundreds of requests concurrently, so arrival order at
the node differs slightly from the trace; this is a sanity check, the
protocol 11.2 test is sim/experiments/agreement.py (in-order replay).

    python -m sim.experiments.latency_simcheck results/unit6/latency_summary.csv TRACE...
"""
import csv, os, sys
from sim.runner import Trace, capacity_for, load_trace, run
from sim.policies.classic import LFU, LRU
from sim.policies.modern import S3FIFO, SIEVE
from sim.experiments.latency import FRAC, LIMIT

MK = {"LRU": lambda c: LRU(), "LFU": lambda c: LFU(), "SIEVE": lambda c: SIEVE(), "S3-FIFO": lambda c: S3FIFO(c)}
summary = list(csv.DictReader(open(sys.argv[1], encoding="utf-8")))
print("workload,policy,capacity,sim_hit_ratio,server_median,diff_pp")
for path in sys.argv[2:]:
    name = os.path.basename(path).removesuffix(".csv")
    tr = load_trace(path)
    n = min(LIMIT, len(tr))
    pre = Trace(tr.keys[:n], tr.ops[:n], tr.sizes[:n], tr.costs[:n])
    cap = capacity_for(pre, FRAC)
    for r in summary:
        if r["workload"] == name:
            res = run(pre, MK[r["policy"]](cap), cap)
            s, m = res.hits / res.requests, float(r["hit_ratio_median"])
            print(f"{name},{r['policy']},{cap},{s:.4f},{m:.4f},{100*(m-s):+.2f}", flush=True)
