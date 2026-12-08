"""Write synthetic workloads to disk and print one line per file.

Usage:  python -m sim.workloads.generate --out-dir data/workloads [--only NAME ...]
Output line: NAME  ROWS  SHA256  PATH
"""
from __future__ import annotations

import argparse
import hashlib
import os
import sys

from . import params as P
from .generators import catalogue
from .trace_format import write_lines


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default="data/workloads")
    ap.add_argument("--seed", type=int, default=P.SEED)
    ap.add_argument("--only", nargs="*", default=None)
    a = ap.parse_args(argv)
    os.makedirs(a.out_dir, exist_ok=True)
    cat = catalogue(a.seed)
    names = a.only or list(cat)
    for name in names:
        if name not in cat:
            print(f"unknown workload {name}; choose from {list(cat)}", file=sys.stderr)
            return 2
        path = os.path.join(a.out_dir, f"{name}_seed{a.seed}.csv")
        rows = write_lines(path, cat[name]())
        print(f"{name}  {rows}  {sha256_file(path)}  {path}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
