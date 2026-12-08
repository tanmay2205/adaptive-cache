"""Real-trace subsampling, protocol Section 6 (amendment A5a, decision D-032).

Keep a request iff h24 < 2^24 / 2^k, where h24 is the low 24 bits of
MurmurHash3 x86 32-bit (seed 0, unsigned) of the key (or session id) encoded
as UTF-8. Library call: mmh3.hash(data, 0, False) - checked against the mmh3
documentation example and Wikipedia's seed-0 test vectors (tests).
k = smallest value in 0..24 whose kept-request count is <= the cap.

Usage:
  python -m sim.workloads.sampling IN.csv OUT.csv [--by key|session] [--cap N]
Writes OUT.csv and OUT.manifest.json (protocol 6.6).
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
import subprocess

import mmh3

from .trace_format import HEADER, iter_rows

P24 = 1 << 24
CAP = 5_000_000          # protocol 6.1 step 5 (ASSUMPTION there)
MIN_UNIQUE = 100_000     # protocol 6.4 floor (ASSUMPTION there)
FIELD = {"key": 2, "session": 1}


def murmur32(text: str) -> int:
    return mmh3.hash(text.encode("utf-8"), 0, False)


def max_k(text: str) -> int:
    """Largest k for which this item is kept (kept for every k' <= max_k)."""
    h24 = murmur32(text) & (P24 - 1)
    return 24 - h24.bit_length()


def kept(text: str, k: int) -> bool:
    return (murmur32(text) & (P24 - 1)) < (P24 >> k)


def count_pass(path: str, by: str = "key") -> tuple[list[int], int, int]:
    """Return (kept requests for k = 0..24, total requests, unique items)."""
    col = FIELD[by]
    hist = [0] * 25
    cache: dict[str, int] = {}
    total = 0
    with open(path, "r", encoding="utf-8", newline="") as f:
        for _, fl in iter_rows(f):
            item = fl[col]
            m = cache.get(item)
            if m is None:
                m = cache[item] = max_k(item)
            hist[m] += 1
            total += 1
    counts, acc = [0] * 25, 0
    for k in range(24, -1, -1):
        acc += hist[k]
        counts[k] = acc                 # requests whose max_k >= k
    return counts, total, len(cache)


def choose_k(counts: list[int], cap: int = CAP) -> int | None:
    for k, c in enumerate(counts):
        if c <= cap:
            return k
    return None


def write_sample(src: str, dst: str, k: int, by: str = "key") -> tuple[int, int]:
    col = FIELD[by]
    n, objs = 0, set()
    with open(src, "r", encoding="utf-8", newline="") as f, \
            open(dst, "w", encoding="utf-8", newline="\n") as g:
        g.write(HEADER + "\n")
        for _, fl in iter_rows(f):
            if kept(fl[col], k):
                g.write(",".join(fl) + "\n")
                n += 1
                objs.add(fl[2])
    return n, len(objs)


def git_commit() -> str:
    try:
        return subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True,
                              text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def prepare(src: str, dst: str, by: str = "key", cap: int = CAP,
            min_unique: int = MIN_UNIQUE) -> dict:
    counts, total, _ = count_pass(src, by)
    k = choose_k(counts, cap)
    man = {"source_file": os.path.basename(src), "full_requests": total,
           "hash": "MurmurHash3_x86_32 (mmh3.hash, unsigned)", "seed": 0,
           "sampled_by": by, "cap": cap, "k": k, "rate": None,
           "tool_git_commit": git_commit(), "date": datetime.date.today().isoformat()}
    if k is None:
        man["rejected"] = "no k <= 24 meets the cap"
        return man
    _, full_unique = _unique_keys(src)
    n, uniq = write_sample(src, dst, k, by)
    man.update({"full_unique_objects": full_unique, "rate": f"2^-{k}",
                "sampled_requests": n, "sampled_unique_objects": uniq})
    if uniq < min_unique:
        man["rejected"] = f"sampled unique objects {uniq} < floor {min_unique}"
    return man


def _unique_keys(path: str) -> tuple[int, int]:
    seen, n = set(), 0
    with open(path, "r", encoding="utf-8", newline="") as f:
        for _, fl in iter_rows(f):
            seen.add(fl[2])
            n += 1
    return n, len(seen)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("dst")
    ap.add_argument("--by", choices=sorted(FIELD), default="key")
    ap.add_argument("--cap", type=int, default=CAP)
    a = ap.parse_args(argv)
    man = prepare(a.src, a.dst, a.by, a.cap)
    with open(os.path.splitext(a.dst)[0] + ".manifest.json", "w",
              encoding="utf-8", newline="\n") as f:
        json.dump(man, f, indent=2)
        f.write("\n")
    print(json.dumps(man))
    return 1 if "rejected" in man else 0


if __name__ == "__main__":
    raise SystemExit(main())
