"""Unit 4 headroom analysis and gate (rule D-065, fixed before the run).

    python -m sim.analysis.headroom --in results/unit4/mrc_objects.csv \
        --out-dir results/unit4

Per cell (workload x cache size): best heuristic of H by protocol 13.2 (lowest
miss ratio, ties to the earlier name alphabetically), absolute gap
MR_best - MR_OPT (blueprint Phase 4) and relative gap (MR_best - MR_OPT) /
MR_OPT (protocol 7.4). Per trace: ROOM = mean over sizes of
(MR_best - MR_OPT) / MR_best. A trace has room if ROOM >= 2% (protocol 13.4).
Writes headroom.csv, headroom_heatmap.png and headroom.md.
"""
from __future__ import annotations

import argparse
import csv
import os
from collections import defaultdict

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402

H = ("CLOCK", "FIFO", "LFU", "LRU", "S3-FIFO", "SIEVE", "W-TinyLFU")
POOL = ("W1_zipf_a0.6", "W1_zipf_a0.8", "W1_zipf_a1.0", "W1_zipf_a1.2",
        "W3_loop", "W4_scan", "W5_shift", "W6_burst")
ROOM_MIN = 0.02
# One-hue sequential ramp, light (small gap) to dark (large gap): the blue
# 100 -> 700 steps of the dataviz reference palette.
RAMP = ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac",
        "#0e3d7e"]


def load(path: str) -> dict[str, dict[float, dict[str, float]]]:
    mr: dict = defaultdict(lambda: defaultdict(dict))
    with open(path, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            mr[r["workload"]][float(r["cache_size_frac"])][r["policy"]] = (
                1.0 - float(r["hit_ratio"]))
    return mr


def analyse(mr) -> tuple[list[dict], dict[str, float]]:
    cells, room = [], {}
    for w in sorted(mr):
        parts = []
        for s in sorted(mr[w]):
            m = mr[w][s]
            best = min(sorted(p for p in H if p in m), key=lambda p: m[p])
            b, o = m[best], m["OPT"]
            parts.append((b - o) / b if b > 0 else 0.0)
            cells.append({"workload": w, "cache_size_frac": s,
                          "best_heuristic": best, "mr_best": b, "mr_opt": o,
                          "gap_abs": b - o,
                          "gap_rel": (b - o) / o if o > 0 else float("nan")})
        room[w] = sum(parts) / len(parts)
    return cells, room


def heatmap(cells, out: str) -> None:
    ws = sorted({c["workload"] for c in cells})
    ss = sorted({c["cache_size_frac"] for c in cells})
    g = {(c["workload"], c["cache_size_frac"]): c for c in cells}
    z = [[100 * g[w, s]["gap_abs"] for s in ss] for w in ws]
    vmax = max(max(r) for r in z) or 1.0
    cmap = LinearSegmentedColormap.from_list("blue", RAMP)
    fig, ax = plt.subplots(figsize=(8.6, 0.48 * len(ws) + 1.6))
    im = ax.imshow(z, cmap=cmap, vmin=0, vmax=vmax, aspect="auto")
    for i, w in enumerate(ws):
        for j, s in enumerate(ss):
            c = g[w, s]
            v = z[i][j]
            ax.text(j, i, f"{v:.1f}\n{c['best_heuristic']}", ha="center",
                    va="center", fontsize=7,
                    color="white" if v > 0.55 * vmax else "#1f1f1f")
    ax.set_xticks(range(len(ss)), [f"{100 * s:g}%" for s in ss])
    ax.set_yticks(range(len(ws)), ws)
    ax.set_xlabel("cache size (fraction of unique objects)")
    ax.set_title("Gap from the best heuristic to OPT (miss ratio, "
                 "percentage points)\nobject-count capacity, 10% warm-up; "
                 "cell text: gap, best heuristic", fontsize=10, loc="left")
    for sp in ax.spines.values():
        sp.set_visible(False)
    cb = fig.colorbar(im, ax=ax, fraction=0.03, pad=0.02)
    cb.outline.set_visible(False)
    cb.set_label("percentage points")
    fig.tight_layout()
    fig.savefig(out, dpi=150)
    plt.close(fig)


def write_md(cells, room, out: str) -> str:
    has = [w for w in POOL if w in room and room[w] >= ROOM_MIN]
    verdict = ("PROCEED: learned eviction has room on " + ", ".join(has)
               if has else
               "SHIFT EMPHASIS: no pool trace has room >= 2%")
    lines = ["# Unit 4 headroom (rule D-065)", "",
             "Object-count capacity, six sizes, 10% warm-up. H = "
             + ", ".join(H) + ". [RAN-CC]", "",
             f"**Gate verdict: {verdict}.**", "",
             "ROOM = mean over sizes of (MR_best - MR_OPT) / MR_best, the "
             "largest per-trace gain any policy could reach (upper bound, not "
             "a forecast).", "",
             "| Trace | In H1 pool | ROOM | Has room (>= 2%) |",
             "|---|---|---|---|"]
    for w in sorted(room):
        pool = w in POOL
        lines.append(f"| {w} | {'yes' if pool else 'no'} | "
                     f"{100 * room[w]:.1f}% | "
                     f"{('yes' if room[w] >= ROOM_MIN else 'no') if pool else 'not gated'} |")
    lines += ["", "| Trace | Size | Best heuristic | MR best | MR OPT | "
              "Gap (pp) | Gap / OPT |", "|---|---|---|---|---|---|---|"]
    for c in cells:
        lines.append(f"| {c['workload']} | {100 * c['cache_size_frac']:g}% | "
                     f"{c['best_heuristic']} | {c['mr_best']:.4f} | "
                     f"{c['mr_opt']:.4f} | {100 * c['gap_abs']:.2f} | "
                     f"{100 * c['gap_rel']:.1f}% |")
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")
    return verdict


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="inp", required=True)
    ap.add_argument("--out-dir", required=True)
    a = ap.parse_args(argv)
    os.makedirs(a.out_dir, exist_ok=True)
    cells, room = analyse(load(a.inp))
    with open(os.path.join(a.out_dir, "headroom.csv"), "w", encoding="utf-8",
              newline="\n") as f:
        w = csv.DictWriter(f, list(cells[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(cells)
    heatmap(cells, os.path.join(a.out_dir, "headroom_heatmap.png"))
    print(write_md(cells, room, os.path.join(a.out_dir, "headroom.md")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
