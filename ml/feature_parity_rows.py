"""Write the Python side of the Go feature parity test (Unit 8B, inc 3).

Each file is a replay script for cache/internal/model.Features:
  R,t,key,op,size,cost        a request (op GET, SET or DELETE)
  Q,t,key,f_0,...,f_11        the Python features of key at time t (before request t)
Before every 5th request the script asks for the requested key and for 3 keys
drawn from those seen so far. Values use repr (exact in Go's ParseFloat).

Files: a synthetic trace (Zipf keys, varying sizes, 2% DELETE, W = 40, so the
windows and the history trimming are exercised) and the first 20,000 requests
of R1 with the window of its 1% model.

    python -m ml.feature_parity_rows
"""
from __future__ import annotations

import gzip
import json
import os
import random

from ml.features import FeatureState
from sim.runner import load_trace

OUT = "cache/internal/model/testdata/features"


def write(name: str, reqs: list[tuple], window: int, seed: int = 0) -> None:
    rng = random.Random(seed)
    fs = FeatureState(window)
    seen: list[str] = []
    q = 0
    with gzip.open(os.path.join(OUT, name + ".csv.gz"), "wt", encoding="utf-8", newline="\n") as f:
        f.write(f"W,{window}\n")
        for t, (k, op, s, c) in enumerate(reqs):
            if t % 5 == 0:
                for key in [k] + ([rng.choice(seen) for _ in range(3)] if seen else []):
                    f.write(f"Q,{t},{key}," + ",".join(repr(float(x)) for x in fs.features(key, t)) + "\n")
                    q += 1
            f.write(f"R,{t},{k},{op},{s},{c!r}\n")
            fs.observe(k, op, s, c, t)
            seen.append(k)
    print(f"{name}: {len(reqs)} requests, {q} feature rows, W={window}")


def main() -> int:
    os.makedirs(OUT, exist_ok=True)
    rng = random.Random(1)
    syn = []
    for _ in range(30_000):
        k = f"k{min(int(rng.paretovariate(0.8)), 3000)}"
        op = "DELETE" if rng.random() < 0.02 else ("SET" if rng.random() < 0.2 else "GET")
        syn.append((k, op, rng.choice((1, 10, 100, 4096)), rng.choice((1.0, 2.5, 0.125))))
    write("synthetic_w40", syn, 40)
    tr = load_trace("data/prepared/R1_cluster45_sampled.csv")
    n = 20_000
    with open("results/unit8b/models/R1_cluster45_sampled__f0.01__lr-l3-K16.json", encoding="utf-8") as f:
        w = json.load(f)["window_W"]
    write("r1_prefix20k", list(zip(tr.keys[:n], tr.ops[:n], tr.sizes[:n], tr.costs[:n])), w)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
