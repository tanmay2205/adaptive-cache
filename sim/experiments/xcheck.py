"""Cross-check our simulator against libCacheSim (blueprint Phase 3 exit
criterion). libCacheSim is built and run outside this repo (D-058).

    python -m sim.experiments.xcheck prepare --trace-dir data/workloads/run1 \
        --work D:/Coding/ext/xcheck
    (run work/run.sh inside the libCacheSim build container, saving stdout
     to work/lcs_output.txt)
    python -m sim.experiments.xcheck compare --trace-dir data/workloads/run1 \
        --lcs-output work/lcs_output.txt --out results/unit3/xcheck.csv

Rule fixed before any comparison (D-058): no warm-up on either side, object
count capacity, the same integer capacities; a cell matches if
|MR_ours - MR_libCacheSim| <= 0.00006 (libCacheSim prints 4 decimals).
Unit 4 adds `--set modern` (SIEVE, S3-FIFO as S3FIFOv0, W-TinyLFU); W-TinyLFU
uses the tolerance 0.01 fixed before its run (D-063), the others 0.00006.
"""
from __future__ import annotations

import argparse
import csv
import glob
import os
import re
from concurrent.futures import ProcessPoolExecutor

from sim.policies.classic import CLOCK, LFU, LRU
from sim.policies.fifo import FIFO
from sim.policies.modern import S3FIFO, SIEVE, WTinyLFU
from sim.policies.opt import OPT
from sim.runner import capacity_for, load_trace, run

SIZES = (0.01, 0.10, 0.40)
TOL = 0.00006
LCS_NAME = {"FIFO": "FIFO", "LRU": "LRU", "LFU": "LFU", "Clock": "CLOCK",
            "Belady": "OPT", "Sieve": "SIEVE", "S3FIFOv0-0.1000-2": "S3-FIFO",
            "WTinyLFU-w0.01-SLRU": "W-TinyLFU"}
TOLS = {"W-TinyLFU": 0.01}             # D-063; every other policy uses TOL
SETS = {
    "classic": lambda tr, cap: [FIFO(), LRU(), LFU(), CLOCK(), OPT(tr)],
    "modern": lambda tr, cap: [SIEVE(), S3FIFO(cap), WTinyLFU(cap)],
}
PARAMS = ("time-col=1, obj-id-col=2, obj-size-col=3, obj-id-is-num=true, "
          "delimiter=,, has-header=true")
LINE = re.compile(r"^(\S+?)(?:\.csv)?(?:\.oracleGeneral)?\s+(\S+)\s+cache size"
                  r"\s+(\d+),\s+(\d+) req, miss ratio ([0-9.]+)")


def name_of(path: str) -> str:
    return os.path.basename(path).removesuffix("_seed0.csv")


def prepare(trace_dir: str, work: str, policy_set: str = "classic") -> None:
    os.makedirs(work, exist_ok=True)
    lines = ["#!/bin/bash", "set -e", "cd /x", "B=/src/_build/bin"]
    for p in sorted(glob.glob(os.path.join(trace_dir, "*.csv"))):
        tr = load_trace(p)
        w = name_of(p)
        ids: dict[str, int] = {}
        with open(os.path.join(work, f"{w}.csv"), "w", newline="\n") as f:
            f.write("time,id,size\n")
            for t, k in enumerate(tr.keys):
                f.write(f"{t},{ids.setdefault(k, len(ids) + 1)},1\n")
        caps = ",".join(str(capacity_for(tr, s)) for s in SIZES)
        if policy_set == "modern":
            lines.append(f"$B/cachesim {w}.csv csv sieve,s3fifov0,wtinyLFU "
                         f"{caps} --ignore-obj-size 1 -t '{PARAMS}' "
                         f"2>/dev/null")
            continue
        lines.append(f"$B/cachesim {w}.csv csv fifo,lru,lfu,clock {caps} "
                     f"--ignore-obj-size 1 -t '{PARAMS}' 2>/dev/null")
        lines.append(f"$B/traceConv {w}.csv csv -t '{PARAMS}' "
                     f"--output-format=oracleGeneral -o {w}.oracleGeneral "
                     f">/dev/null 2>&1")
        lines.append(f"$B/cachesim {w}.oracleGeneral oracleGeneral belady "
                     f"{caps} --ignore-obj-size 1 2>/dev/null")
    with open(os.path.join(work, "run.sh"), "w", newline="\n") as f:
        f.write("\n".join(lines) + "\n")
    print(f"prepared {len(lines) - 4} commands in {work}/run.sh")


def parse(path: str) -> dict[tuple[str, str, int], float]:
    out = {}
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            m = LINE.match(line.strip())
            if m and m.group(2) in LCS_NAME:
                w, pol, cap, _, mr = m.groups()
                out[(w, LCS_NAME[pol], int(cap))] = float(mr)
    return out


def ours(path: str, policy_set: str = "classic"
         ) -> list[tuple[str, str, float, int, float]]:
    tr = load_trace(path)
    rows = []
    for s in SIZES:
        cap = capacity_for(tr, s)
        for p in SETS[policy_set](tr, cap):
            rows.append((name_of(path), p.name, s, cap,
                         run(tr, p, cap, warmup=0).miss_ratio))
    return rows


def compare(trace_dir: str, lcs_output: str, out: str,
            policy_set: str = "classic") -> int:
    theirs = parse(lcs_output)
    paths = sorted(glob.glob(os.path.join(trace_dir, "*.csv")))
    with ProcessPoolExecutor(6) as ex:
        mine = [r for rows in ex.map(ours, paths, [policy_set] * len(paths))
                for r in rows]
    bad = missing = 0
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        f.write("workload,policy,cache_size_frac,capacity,mr_ours,"
                "mr_libcachesim,abs_diff,match\n")
        for w, pol, s, cap, mr in mine:
            lc = theirs.get((w, pol, cap))
            if lc is None:
                missing += 1
                f.write(f"{w},{pol},{s},{cap},{mr:.6f},,,MISSING\n")
                continue
            d = abs(mr - lc)
            ok = d <= TOLS.get(pol, TOL)
            bad += not ok
            f.write(f"{w},{pol},{s},{cap},{mr:.6f},{lc:.4f},{d:.6f},"
                    f"{'yes' if ok else 'NO'}\n")
    print(f"cells={len(mine)} matched={len(mine) - bad - missing} "
          f"mismatched={bad} missing={missing} tolerance={TOL} "
          f"(W-TinyLFU {TOLS['W-TinyLFU']})")
    return 0 if bad == 0 and missing == 0 else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    a1 = sub.add_parser("prepare")
    a1.add_argument("--trace-dir", required=True)
    a1.add_argument("--work", required=True)
    a1.add_argument("--set", default="classic", choices=sorted(SETS))
    a2 = sub.add_parser("compare")
    a2.add_argument("--trace-dir", required=True)
    a2.add_argument("--lcs-output", required=True)
    a2.add_argument("--out", required=True)
    a2.add_argument("--set", default="classic", choices=sorted(SETS))
    a = ap.parse_args(argv)
    if a.cmd == "prepare":
        prepare(a.trace_dir, a.work, a.set)
        return 0
    return compare(a.trace_dir, a.lcs_output, a.out, a.set)


if __name__ == "__main__":
    raise SystemExit(main())
