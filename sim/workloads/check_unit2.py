"""Unit 2 exit checks on the full-size synthetic workloads.

Thresholds were written BEFORE the full-size statistics were looked at
(committed in the same increment; see decision D-052). Usage:
  python -m sim.workloads.check_unit2 GENERATE_LOG STATS_DIR RUN1_DIR
"""
from __future__ import annotations

import json
import os
import sys

from . import params as P
from .trace_format import validate_file

ALPHA_TOL = 0.05


def read_hashes(log: str) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    for line in open(log, encoding="utf-8"):
        parts = line.split()
        if len(parts) == 4 and parts[0].startswith("W") and len(parts[2]) == 64:
            out.setdefault(parts[0], []).append(parts[2])
    return out


def checks(stats: dict[str, dict], hashes: dict[str, list[str]], run1: str) -> list[tuple[str, bool, str]]:
    res = []

    def add(name, ok, detail):
        res.append((name, bool(ok), detail))

    for w, s in sorted(stats.items()):
        h = hashes.get(w, [])
        add(f"{w}: byte-identical on regeneration", len(h) == 2 and h[0] == h[1],
            f"sha256 {h[0][:16] if h else '?'}... x{len(h)}")
        add(f"{w}: 2,000,000 requests", s["requests"] == P.N_REQUESTS, str(s["requests"]))
        add(f"{w}: >= 100,000 unique keys (floor, report only)", s["unique_keys"] >= 100_000,
            str(s["unique_keys"]))
    for a in P.W1_ALPHAS:
        s = stats[f"W1_zipf_a{a}"]
        fit = s["zipf_alpha_fit_ranks_1_1000"]
        add(f"W1 a={a}: fitted alpha within {ALPHA_TOL}", abs(fit - a) <= ALPHA_TOL, f"{fit:.3f}")
    s = stats["W2_uniform"]
    add("W2: no skew (fitted alpha < 0.1)", s["zipf_alpha_fit_ranks_1_1000"] < 0.1,
        f"{s['zipf_alpha_fit_ranks_1_1000']:.3f}")
    s = stats["W3_loop"]
    bg = round(P.W3_BACKGROUND_FRACTION * P.N_REQUESTS)
    add("W3: unique = loop + background keys", s["unique_keys"] == P.W3_LOOP_KEYS + bg,
        str(s["unique_keys"]))
    ratio = P.W3_LOOP_KEYS / (0.10 * s["unique_keys"])
    add("W3: loop / cache at 10% size in [1.09, 1.11]", 1.09 <= ratio <= 1.11, f"{ratio:.4f}")
    s = stats["W4_scan"]
    scans = (P.N_REQUESTS // (P.W4_HOT_RUN + P.W4_SCAN_RUN)) * P.W4_SCAN_RUN
    add("W4: unique = hot set + scan keys", s["unique_keys"] == P.W4_HOT_KEYS + scans,
        str(s["unique_keys"]))
    add("W4: one-hit fraction = scans / unique (+-0.001)",
        abs(s["one_hit_wonder_fraction"] - scans / (P.W4_HOT_KEYS + scans)) < 0.001,
        f"{s['one_hit_wonder_fraction']:.4f}")
    add("W5: more unique keys than static W1 a=1.0 (hot set moves)",
        stats["W5_shift"]["unique_keys"] > stats["W1_zipf_a1.0"]["unique_keys"],
        f"{stats['W5_shift']['unique_keys']} vs {stats['W1_zipf_a1.0']['unique_keys']}")
    s7, s9 = stats["W7_session"], stats["W9_session_sizecost"]
    add("W7: mean requests per session in [9, 12] (model: about 10.6)",
        9 <= s7["mean_requests_per_session"] <= 12, f"{s7['mean_requests_per_session']:.2f}")
    add("W9: same sessions and keys as W7",
        (s7["sessions"], s7["unique_keys"]) == (s9["sessions"], s9["unique_keys"]),
        f"{s9['sessions']} sessions, {s9['unique_keys']} keys")
    s8 = stats["W8_sizecost"]
    p50 = s8["object_size_bytes"]["p50"]
    add("W8: object-size median within 10% of 4096", abs(p50 - 4096) <= 409.6, f"{p50:.0f}")
    c = s8["miss_cost_ms_objects"]
    tot = sum(c.values())
    shares = [c.get(k, 0) / tot for k in ("1.000", "10.000", "100.000")]
    add("W8: cost shares within 0.01 of 0.6/0.3/0.1",
        all(abs(x - y) <= 0.01 for x, y in zip(shares, (0.6, 0.3, 0.1))),
        "/".join(f"{x:.3f}" for x in shares))
    ok6, detail6 = w6_bursts_in_windows(os.path.join(run1, "W6_burst_seed0.csv"))
    add("W6: burst keys only inside their windows, about 50% share", ok6, detail6)
    for w in sorted(stats):
        n = validate_file(os.path.join(run1, f"{w}_seed0.csv"))
        add(f"{w}: full schema check", n == P.N_REQUESTS, f"{n} rows valid")
    return res


def w6_bursts_in_windows(path: str) -> tuple[bool, str]:
    ok, in_window = True, [0] * P.W6_BURSTS
    with open(path, encoding="utf-8") as f:
        next(f)
        for i, line in enumerate(f):
            key = line.split(",", 3)[2]
            if key.startswith("v"):
                b = int(key[1:key.index("_")])
                s = P.W6_FIRST_BURST + b * P.W6_BURST_GAP
                if not s <= i < s + P.W6_BURST_LEN:
                    ok = False
                in_window[b] += 1
    shares = [x / P.W6_BURST_LEN for x in in_window]
    ok = ok and all(0.48 <= x <= 0.52 for x in shares)
    return ok, f"shares {min(shares):.3f}-{max(shares):.3f}"


def main(argv=None) -> int:
    log, stats_dir, run1 = (argv or sys.argv[1:])[:3]
    stats = {}
    for fn in os.listdir(stats_dir):
        if fn.endswith("_seed0.json"):
            stats[fn[:-len("_seed0.json")]] = json.load(open(os.path.join(stats_dir, fn)))
    res = checks(stats, read_hashes(log), run1)
    for name, ok, detail in res:
        print(f"{'PASS' if ok else 'FAIL'}  {name}  [{detail}]")
    fails = sum(not ok for _, ok, _ in res)
    print(f"{len(res) - fails} passed, {fails} failed")
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
