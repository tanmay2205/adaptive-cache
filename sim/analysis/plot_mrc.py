"""Plot Unit 3 miss-ratio curves and write the summary tables.

    python -m sim.analysis.plot_mrc --in results/unit3/mrc_objects.csv \
        --out-dir results/unit3

Writes one PNG per workload (miss ratio against cache size, one line per
policy, OPT dashed), a 12-panel overview PNG, and summary.md with, at each
cache size, the miss ratio per policy, the gap to OPT (protocol 7.4) and the
reduction over FIFO (protocol 7.2 Form A). Ratios are object miss ratios after
warm-up, object-count capacity.
"""
from __future__ import annotations

import argparse
import csv
import os
from collections import defaultdict

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

POLICIES = ("FIFO", "LRU", "LFU", "CLOCK", "OPT")
STYLE = {"FIFO": ("#7f7f7f", "-"), "LRU": ("#1f77b4", "-"),
         "LFU": ("#2ca02c", "-"), "CLOCK": ("#ff7f0e", "-"),
         "OPT": ("#000000", "--")}


def load(path: str) -> dict[str, dict[str, dict[float, float]]]:
    """workload -> policy -> size -> miss ratio"""
    d: dict = defaultdict(lambda: defaultdict(dict))
    with open(path, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            d[r["workload"]][r["policy"]][float(r["cache_size_frac"])] = \
                1.0 - float(r["hit_ratio"])
    return d


def draw(ax, name: str, curves: dict) -> None:
    for p in POLICIES:
        xs = sorted(curves[p])
        c, ls = STYLE[p]
        ax.plot([x * 100 for x in xs], [curves[p][x] for x in xs], ls,
                color=c, marker="o", markersize=3, label=p)
    ax.set_xscale("log")
    ax.set_title(name, fontsize=9)
    ax.set_xlabel("cache size (% of unique objects)", fontsize=8)
    ax.set_ylabel("miss ratio", fontsize=8)
    ax.set_ylim(0, 1.02)
    ax.grid(alpha=0.3)
    ax.tick_params(labelsize=7)


def summary(d: dict) -> str:
    out = ["# Unit 3 miss-ratio summary (object-count capacity, after warm-up)",
           "", "Gap to OPT = (MR_p - MR_OPT) / MR_OPT (protocol 7.4). "
           "Reduction over FIFO = (MR_FIFO - MR_p) / MR_FIFO (Form A, 7.2). "
           "Source: results/unit3/mrc_objects.csv [RAN-CC].", ""]
    for w in sorted(d):
        out += [f"## {w}", "",
                "| size | " + " | ".join(f"MR {p}" for p in POLICIES)
                + " | best non-OPT | its gap to OPT | its reduction over FIFO |",
                "|---" * (len(POLICIES) + 4) + "|"]
        for s in sorted(d[w]["OPT"]):
            mr = {p: d[w][p][s] for p in POLICIES}
            best = min(("FIFO", "LRU", "LFU", "CLOCK"), key=lambda p: (mr[p], p))
            gap = (mr[best] - mr["OPT"]) / mr["OPT"] if mr["OPT"] else float("nan")
            red = ((mr["FIFO"] - mr[best]) / mr["FIFO"]
                   if mr["FIFO"] else float("nan"))
            out.append(f"| {s * 100:g}% | "
                       + " | ".join(f"{mr[p]:.4f}" for p in POLICIES)
                       + f" | {best} | {gap:+.1%} | {red:+.1%} |")
        out.append("")
    return "\n".join(out)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="inp", required=True)
    ap.add_argument("--out-dir", required=True)
    a = ap.parse_args(argv)
    d = load(a.inp)
    os.makedirs(a.out_dir, exist_ok=True)
    for w in sorted(d):
        fig, ax = plt.subplots(figsize=(5, 3.6))
        draw(ax, w, d[w])
        ax.legend(fontsize=7)
        fig.tight_layout()
        fig.savefig(os.path.join(a.out_dir, f"mrc_{w}.png"), dpi=150)
        plt.close(fig)
    names = sorted(d)
    cols = 4
    rows = (len(names) + cols - 1) // cols
    fig, axes = plt.subplots(rows, cols, figsize=(16, 3.4 * rows))
    for ax, w in zip(axes.flat, names):
        draw(ax, w, d[w])
    for ax in list(axes.flat)[len(names):]:
        ax.axis("off")
    axes.flat[0].legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(os.path.join(a.out_dir, "mrc_overview.png"), dpi=130)
    plt.close(fig)
    with open(os.path.join(a.out_dir, "summary.md"), "w", encoding="utf-8",
              newline="\n") as f:
        f.write(summary(d) + "\n")
    print(f"plots={len(names) + 1} summary=summary.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
