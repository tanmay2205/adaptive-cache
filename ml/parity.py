"""Online vs offline feature parity (blueprint Phase 7 exit; reading chosen by
the owner, D-102: Python features from the node's telemetry log must equal
Python features from the trace).

read_telemetry turns a node telemetry CSV (blueprint 3.4) into a request
stream; compare feeds both streams to ml.features.FeatureState and checks,
at every request t, the features of the requested key and of up to `extra`
other recently seen keys. miss_cost is not compared: the telemetry format has
no cost column, so the online side cannot know it (stated, not hidden).

run(): build the Go binaries, start a backend and a node with -telemetry,
replay the first `limit` requests of a trace IN ORDER (loadgen replay mode,
one request at a time, so the log order is the trace order), then compare.
CLI: python -m ml.parity TRACE --limit 100000 --out results/unit7/parity_X.txt
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import subprocess
import sys
import tempfile
import urllib.request
from typing import Iterable, TextIO

from ml.features import FEATURE_NAMES, FeatureState
from sim.runner import Trace

PARITY_FEATURES = tuple(n for n in FEATURE_NAMES if n != "miss_cost")


def read_telemetry(f: TextIO) -> list[tuple[str, str, int, bool, bool]]:
    """(key, op, size, prefetched, hit) per event, in file order."""
    r = csv.DictReader(f)
    return [(row["key"], row["op"], int(row["size"]), row["prefetched"] == "1", row["hit"] == "1")
            for row in r]


def compare(tr: Trace, online: list[tuple[str, str, int, bool, bool]], window: int,
            extra: int = 4) -> dict:
    idx = [FEATURE_NAMES.index(n) for n in PARITY_FEATURES]
    off, on = FeatureState(window), FeatureState(window)
    n = min(len(tr), len(online))
    order_mm = abs(len(tr) - len(online))
    checked = mism = 0
    by_feature = {n: 0 for n in PARITY_FEATURES}
    # request-level size differences: node-logged size vs trace size_bytes
    size_diff = size_diff_stored = 0
    stored: dict[str, int] = {}  # size of the value the node holds: last SET or GET-miss fill
    first: list = []
    recent: list[str] = []
    for t in range(n):
        k, op = tr.keys[t], tr.ops[t]
        ok, oop, osize, opf, ohit = online[t]
        if (ok, oop) != (k, op):
            order_mm += 1
        for q in [k, *recent[-extra:]]:
            a, b = off.features(q, t), on.features(q, t)
            checked += 1
            if any(a[i] != b[i] for i in idx):
                mism += 1
                for i in idx:
                    if a[i] != b[i]:
                        by_feature[FEATURE_NAMES[i]] += 1
                if len(first) < 5:
                    first.append({"t": t, "key": q, "offline": a, "online": b})
        if op != "DELETE" and osize != tr.sizes[t]:
            size_diff += 1
            # a GET hit served the value stored earlier (by a SET or a GET-miss
            # fill) whose size differs from this request's trace size_bytes
            if op == "GET" and ohit and stored.get(k) == osize:
                size_diff_stored += 1
        if oop == "DELETE":
            stored.pop(ok, None)
        elif oop == "SET" or not ohit:
            stored[ok] = osize
        off.observe(k, op, tr.sizes[t], tr.costs[t], t)
        on.observe(ok, oop, osize, 0.0, t, prefetch=opf)
        if op != "DELETE":
            recent.append(k)
            if len(recent) > 64:
                recent = recent[-extra:]
    return {"requests": n, "trace_len": len(tr), "telemetry_len": len(online),
            "order_mismatches": order_mm, "checked": checked, "mismatches": mism,
            "mismatches_by_feature": by_feature,
            "requests_size_differs": size_diff,
            "requests_size_differs_hit_served_stored_value": size_diff_stored,
            "features": list(PARITY_FEATURES), "first_mismatches": first}


def run(trace_path: str, limit: int, window: int, out: str) -> dict:
    from sim.experiments.agreement import build, free_port, start, start_node, stop
    from sim.runner import load_trace
    full = load_trace(trace_path)
    tr = Trace(full.keys[:limit], full.ops[:limit], full.sizes[:limit], full.costs[:limit])
    tmp = tempfile.mkdtemp(prefix="parity-")
    exe = build(tmp)
    tel = os.path.join(tmp, "telemetry.csv")
    log = open(out + ".log", "w", encoding="utf-8")
    bport = free_port()
    backend = start([exe["backend"], "-addr", f"127.0.0.1:{bport}", "-delays", "0ms"],
                    f"http://127.0.0.1:{bport}/stats", log)
    try:
        nport, node = _start_node_with_telemetry(exe, bport, tel, log, start, free_port)
        try:
            subprocess.run([exe["loadgen"], "-node", f"http://127.0.0.1:{nport}", "-trace",
                            trace_path, "-mode", "replay", "-limit", str(limit), "-warmup", "0",
                            "-experiment", "PARITY7", "-workload", os.path.basename(trace_path),
                            "-policy", "LRU", "-frac", "0", "-out", os.path.join(tmp, "res.csv")],
                           check=True, stdout=log, stderr=subprocess.STDOUT)
            with urllib.request.urlopen(f"http://127.0.0.1:{nport}/metrics") as r:
                m = json.load(r)
        finally:
            stop(node)
    finally:
        stop(backend)
    with open(tel, encoding="utf-8", newline="") as f:
        online = read_telemetry(f)
    res = compare(tr, online, window)
    res.update({"trace": trace_path.replace("\\", "/"), "limit": limit, "window": window,
                "telemetry_written": m["TelemetryWritten"], "telemetry_dropped": m["TelemetryDropped"]})
    return res


def _start_node_with_telemetry(exe, bport, tel, log, start, free_port):
    for _ in range(5):  # Windows port refusals (D-092)
        nport = free_port()
        try:
            return nport, start([exe["node"], "-addr", f"127.0.0.1:{nport}", "-backend",
                                 f"http://127.0.0.1:{bport}", "-policy", "LRU", "-capacity",
                                 "1000", "-shards", "16", "-sweep", "0", "-telemetry", tel],
                                f"http://127.0.0.1:{nport}/metrics", log)
        except RuntimeError:
            continue
    raise RuntimeError("node did not start")


def main(argv: Iterable[str] | None = None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("trace")
    ap.add_argument("--limit", type=int, default=100_000)
    ap.add_argument("--window", type=int, default=1000)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    res = run(a.trace, a.limit, a.window, a.out)
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(res, f, indent=2)
    print(json.dumps({k: v for k, v in res.items() if k != "first_mismatches"}))
    sys.exit(0 if res["mismatches"] == 0 and res["order_mismatches"] == 0
             and res["telemetry_dropped"] == 0 else 1)


if __name__ == "__main__":
    main()
