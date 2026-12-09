"""Golden test data: expected simulator output for the Go cache (blueprint
Phase 5, amendment A4, protocol 11.1 and 16).

    python -m sim.experiments.golden            # write the files
    python -m sim.experiments.golden --check    # regenerate in memory, compare

For each short trace and each policy that exists in both tracks (FIFO, LRU,
LFU, SIEVE, S3-FIFO) at 3 capacities, the simulator runs with object-count
capacity, no warm-up and recording on. One gzip file per trace holds:

    trace <name> <requests>
    G <key> | D <key>                     one line per request (GET / DELETE)
    run <policy> <capacity> <hits> <evictions>
    H | m [evicted keys...]               one line per non-DELETE request
    end

The Go test cache/internal/store/golden_test.go replays the same trace through
the store with one shard, no TTL and object-count capacity, and needs the
same lines exactly. gzip mtime is 0 so the files are byte-reproducible.
"""
from __future__ import annotations

import argparse
import gzip
import io
import os
import sys

from sim.policies.classic import LFU, LRU
from sim.policies.fifo import FIFO
from sim.policies.modern import S3FIFO, SIEVE
from sim.runner import capacity_for, make_trace, run
from sim.workloads import generators as G

OUT_DIR = os.path.join("cache", "internal", "store", "testdata", "golden")
N = 6000
FRACS = (0.01, 0.05, 0.20)
POLICIES = (lambda c: FIFO(), lambda c: LRU(), lambda c: LFU(),
            lambda c: SIEVE(), lambda c: S3FIFO(c))


def _keys(lines) -> list[str]:
    return [ln.split(",")[2] for ln in lines]


def traces() -> dict[str, tuple[list[str], list[str]]]:
    """Short, fixed traces: name -> (keys, ops). Parameters are chosen so the
    traces are small but every policy evicts often (ASSUMPTION, D-078)."""
    w1 = _keys(G.gen_w1(1.0, n=N, universe=2000))
    w3 = _keys(G.gen_w3(n=N, loop_keys=150))
    w4 = _keys(G.gen_w4(n=N, hot_keys=200, hot_run=800, scan_run=300))
    w1d = _keys(G.gen_w1(0.8, seed=1, n=N, universe=1500))
    ops_d = ["DELETE" if i % 17 == 5 else "GET" for i in range(N)]
    return {"g_w1": (w1, ["GET"] * N), "g_w3": (w3, ["GET"] * N),
            "g_w4": (w4, ["GET"] * N), "g_w1del": (w1d, ops_d)}


def render(name: str, keys: list[str], ops: list[str]) -> str:
    tr = make_trace(keys, ops=ops)
    out = [f"trace {name} {len(keys)}"]
    out += [f"{'D' if op == 'DELETE' else 'G'} {k}" for k, op in zip(keys, ops)]
    for frac in FRACS:
        cap = capacity_for(tr, frac)
        for make in POLICIES:
            pol, rec = make(cap), []
            res = run(tr, pol, cap, warmup=0.0, record=rec)
            out.append(f"run {pol.name} {cap} {res.hits} {res.evictions}")
            out += [" ".join(["H" if hit else "m", *ev]) for _, hit, ev in rec]
    out.append("end")
    return "\n".join(out) + "\n"


def gz(text: str) -> bytes:
    buf = io.BytesIO()
    with gzip.GzipFile(fileobj=buf, mode="wb", mtime=0, filename="") as f:
        f.write(text.encode("utf-8"))
    return buf.getvalue()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default=OUT_DIR)
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args(argv)
    os.makedirs(a.out_dir, exist_ok=True)
    bad = 0
    for name, (keys, ops) in traces().items():
        data = gz(render(name, keys, ops))
        path = os.path.join(a.out_dir, f"{name}.txt.gz")
        if a.check:
            with open(path, "rb") as f:
                same = f.read() == data
            print(f"{name}: {'same' if same else 'DIFFERENT'}")
            bad += not same
        else:
            with open(path, "wb") as f:
                f.write(data)
            print(f"{name}: {len(data)} bytes -> {path}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
