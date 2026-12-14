"""H1 on the test window (Unit 8A, block E2). Reads only results CSVs.

Planned analyses (protocol 13.3-13.5, 7.2, 7.3, 9, 10):
  per-trace values of the two primaries (D-112) and the cache-level arm,
  "learning helps overall" on the pool (Holm over the 2 primary tests: object
  miss ratio, object-count capacity; byte capacity is not run in 8A),
  "helps on a trace", the W2 control, Form B next to Form A, 7.3 summaries,
  per-family split, best single fixed heuristic, "model late" and the
  post-model window, and the K sensitivity at 1%, 10%, 40%.

    python -m sim.analysis.e2_h1
"""
from __future__ import annotations

import glob
import json
import math
from collections import defaultdict

import numpy as np

from sim.analysis.e2_analysis import (CONTROL, POOL, REPORTED, best_heuristic, capacity,
                                      cells_of, form_a, form_b, helps_on_trace, holm,
                                      load_rows, overall, per_trace, table)
from sim.analysis.headroom import H

P_LR, P_GB, P_CL = "Learned-lr-l3-K16", "Learned-g20-l3-K8", "CacheLevel-S3FIFO"
PRIMARIES = (P_LR, P_GB)
TRACES = POOL + (CONTROL,) + REPORTED
KSIZES = (0.01, 0.1, 0.4)
BOOT_SEED, BOOT_N = 20261214, 10_000
W = "test"


def results(pattern: str) -> list[dict]:
    return load_rows([p for p in sorted(glob.glob(pattern)) if not p.endswith(".metrics.csv")])


def pct(x: float | None) -> str:
    return "n/a" if x is None or (isinstance(x, float) and math.isnan(x)) else f"{x * 100:+.2f}%"


def bootstrap_ci(v: list[float]) -> tuple[float, float]:
    rng = np.random.default_rng(BOOT_SEED)
    a = np.asarray(v, float)
    means = a[rng.integers(0, len(a), (BOOT_N, len(a)))].mean(axis=1)
    return float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))


def value_on(base, learned, caps, w, pol, sizes, ref_fn) -> float | None:
    """Mean over the given sizes of Form A against ref_fn(cell), seed-mean."""
    vals = []
    for f in sizes:
        runs = learned.get((w, f, W), {}).get(pol)
        if not runs or caps[(w, f)] < 100:
            return None
        vals.append(form_a(ref_fn(base[(w, f, W)]), float(np.mean(list(runs.values())))))
    return float(np.mean(vals))


def plot(pts: dict, hr: dict) -> None:
    """Per-trace value (Form A against the best heuristic) for the three policies."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    pols = PRIMARIES + (P_CL,)
    colors = ("#2a78d6", "#e8862a", "#7a7a7a")
    y = np.arange(len(TRACES))
    fig, ax = plt.subplots(figsize=(8, 6.5))
    h = 0.26
    for i, (p, c) in enumerate(zip(pols, colors)):
        ax.barh(y + (i - 1) * h, [pts[(p, w)]["value"] * 100 for w in TRACES], height=h - 0.03,
                color=c, label=p)
    ax.axvline(0, color="#333", lw=1)
    ax.axvline(2, color="#333", lw=0.8, ls="--")
    ax.text(2.3, -0.6, "+2% (13.4/13.5)", fontsize=8, color="#333")
    ax.set_yticks(y, [w + (" (control)" if w == CONTROL else "") for w in TRACES], fontsize=8)
    ax.invert_yaxis()
    ax.set_xlabel("Per-trace value: % fewer misses than the best heuristic (Form A, test window)")
    ax.set_title("Unit 8A, simulator, object-count capacity, mean of seeds 1-5", fontsize=10)
    ax.grid(axis="x", color="#ddd", lw=0.6)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.legend(fontsize=8, loc="lower left", frameon=False)
    fig.tight_layout()
    fig.savefig("results/unit8a/h1_per_trace.png", dpi=150)
    plt.close(fig)


def main() -> None:
    base_rows = load_rows(["results/unit8a/e2_baselines.csv"])
    base, caps = table(base_rows), capacity(base_rows)
    test_rows = results("results/unit8a/e2_test/*.csv") + results("results/unit8a/e2_cache_level/*.csv")
    learned = table(test_rows)
    ks_rows = results("results/unit8a/e2_ksweep/*.csv")
    ks = table(ks_rows + test_rows)
    out: dict = {"window": W, "pool": list(POOL), "pool_note": "pool incomplete: 9 of 11 units (R2, R3 not prepared; D-110)"}
    md = ["# Unit 8A: H1 on the test window [RAN-CC]", "",
          "Simulator, object-count capacity, object miss ratio. Scored on the test segment (last 30%) "
          "for every policy (13.1). Value = per-trace value of 13.3: mean over sizes (capacity >= 100) of "
          "Form A against the best heuristic of the cell (13.2), learned miss ratio = mean of seeds 1-5. "
          "Positive = fewer misses than the best heuristic.", "",
          f"**Pool incomplete: 9 of 11 units** ({', '.join(POOL)}); R2 and R3 are not prepared (D-110).", "",
          f"Primaries (D-112): LR = {P_LR}, GBDT = {P_GB}. Comparison arm (not a subject of H1, protocol 3): {P_CL}.", ""]

    # sanity: every primary cell present, model late, no-model
    late, nomodel, missing = [], [], []
    for r in test_rows:
        if r["window"] != W:
            continue
        if r.get("no_model") == "1":
            nomodel.append((r["workload"], r["cache_size_frac"], r["policy"], r["seed"]))
        if "model_start" in r and int(r["model_start"]) > int(r["start"]):
            late.append((r["workload"], r["cache_size_frac"], r["policy"], r["seed"]))
    for w in TRACES:
        for f in cells_of(base, caps, w, W):
            for p in PRIMARIES + (P_CL,):
                n = len(learned.get((w, f, W), {}).get(p, {}))
                if n != 5:
                    missing.append((w, f, p, n))
    excluded = sorted({(w, f) for (w, f), c in caps.items() if c < 100 and w in TRACES})
    md += ["## Checks", "",
           f"- Cells with fewer than 5 seeds: {len(missing)} {missing if missing else ''}",
           f"- Cells excluded by the floor of 6.4 (capacity < 100): {len(excluded)} {excluded if excluded else ''}",
           f"- Rows scored with no model (no_model=1): {len(nomodel)}",
           f"- Rows labelled \"model late\" (model started after the test start, protocol 9): {len(late)}", ""]
    out["checks"] = {"missing": missing, "excluded": excluded, "no_model": len(nomodel), "model_late": len(late)}

    # per-trace values
    pts: dict = {}
    for p in PRIMARIES + (P_CL,):
        for w in TRACES:
            pt = per_trace(base, learned, caps, w, p, W)
            if pt is None:
                continue
            sizes = sorted(pt["by_size"])
            fb = []
            for f in sizes:
                _, ref = best_heuristic(base[(w, f, W)])
                fb.append(form_b(ref, float(np.mean(list(learned[(w, f, W)][p].values())))))
            pt["form_b"] = float(np.nanmean(fb))
            pt["vs_fifo"] = value_on(base, learned, caps, w, p, sizes, lambda c: c["FIFO"][""])
            pt["helps"] = helps_on_trace(pt)
            pts[(p, w)] = pt

    for p in PRIMARIES + (P_CL,):
        md += [f"## Per-trace values: {p}", "",
               "| Trace | Set | Value (Form A) | Form B | Seed min | Seed max | Worst size | vs FIFO | Sizes | Helps (13.5) |",
               "|---|---|---|---|---|---|---|---|---|---|"]
        for w in TRACES:
            pt = pts.get((p, w))
            if pt is None:
                md.append(f"| {w} | | missing | | | | | | | |")
                continue
            sv = list(pt["seed_values"].values())
            kind = "pool" if w in POOL else ("control" if w == CONTROL else "reported")
            md.append(f"| {w} | {kind} | {pct(pt['value'])} | {pct(pt['form_b'])} | {pct(min(sv))} | "
                      f"{pct(max(sv))} | {pct(min(pt['by_size'].values()))} | {pct(pt['vs_fifo'])} | "
                      f"{pt['n_sizes']} | {'YES' if pt['helps'] else 'no'} |")
        md.append("")

    # per size, seed mean, Form A (pool + control + reported)
    for p in PRIMARIES + (P_CL,):
        md += [f"### Per size (seed-mean Form A against the best heuristic): {p}", "",
               "| Trace | 0.1% | 1% | 5% | 10% | 20% | 40% |", "|---|---|---|---|---|---|---|"]
        for w in TRACES:
            pt = pts.get((p, w))
            cells = [pct(pt["by_size"].get(f)) if pt and f in pt["by_size"] else "excl." for f in
                     (0.001, 0.01, 0.05, 0.1, 0.2, 0.4)]
            md.append(f"| {w} | " + " | ".join(cells) + " |")
        md.append("")

    # 13.4 overall
    ov = {}
    for p in PRIMARIES + (P_CL,):
        v = [pts[(p, w)]["value"] for w in POOL]
        o = overall(v)
        o["ci95"] = bootstrap_ci(v)
        o["form_b_mean"] = float(np.mean([pts[(p, w)]["form_b"] for w in POOL]))
        o["w1_family_mean"] = float(np.mean([pts[(p, w)]["value"] for w in POOL if w.startswith("W1")]))
        o["other_mean"] = float(np.mean([pts[(p, w)]["value"] for w in POOL if not w.startswith("W1")]))
        vf = [pts[(p, w)]["vs_fifo"] for w in POOL]
        o["vs_fifo"] = {"mean": float(np.mean(vf)), "median": float(np.median(vf)),
                        "p10": float(np.percentile(vf, 10)), "worst_case_degradation": float(-min(vf))}
        ov[p] = o
    adj = holm({p: ov[p]["p_raw"] for p in PRIMARIES})
    md += ["## 13.4 \"Learning helps overall\" (pool of 9)", "",
           f"Holm family = the 2 primary tests run (object miss ratio, object-count capacity). "
           f"Bootstrap: {BOOT_N} resamples of traces, seed {BOOT_SEED}. {P_CL} is shown for comparison only "
           "(not in the Holm family).", "",
           "| Policy | Mean | 95% CI | Median | 10th pct | Min | Non-zero | p (raw) | p (Holm) | Mean >= 2% | p < 0.05 | 10th pct >= -1% | Helps overall |",
           "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for p in PRIMARIES + (P_CL,):
        o = ov[p]
        o["p_holm"] = adj.get(p)
        c1, c3 = o["mean"] >= 0.02, o["p10"] >= -0.01
        c2 = o["p_holm"] is not None and o["p_holm"] < 0.05
        o["helps_overall"] = bool(c1 and c2 and c3) if p in PRIMARIES else None
        ph = "n/a" if o["p_holm"] is None else f"{o['p_holm']:.4f}"
        pr = "n/a" if o["p_raw"] is None else f"{o['p_raw']:.4f}"
        md.append(f"| {p} | {pct(o['mean'])} | [{pct(o['ci95'][0])}, {pct(o['ci95'][1])}] | {pct(o['median'])} | "
                  f"{pct(o['p10'])} | {pct(o['min'])} | {o['n_nonzero']} | {pr} | {ph} | {c1} | {c2} | {c3} | "
                  f"{'n/a (arm)' if p == P_CL else ('YES' if o['helps_overall'] else 'NO')} |")
    md += ["", "| Policy | Form B mean | W1 family mean (4) | Other pool mean (5) | vs FIFO: mean | median | 10th pct | worst-case degradation |",
           "|---|---|---|---|---|---|---|---|"]
    for p in PRIMARIES + (P_CL,):
        o = ov[p]
        md.append(f"| {p} | {pct(o['form_b_mean'])} | {pct(o['w1_family_mean'])} | {pct(o['other_mean'])} | "
                  f"{pct(o['vs_fifo']['mean'])} | {pct(o['vs_fifo']['median'])} | {pct(o['vs_fifo']['p10'])} | "
                  f"{pct(o['vs_fifo']['worst_case_degradation'])} |")
    md.append("")
    out["overall"] = ov

    # 13.5 and W2
    helps = {p: [w for w in TRACES if (p, w) in pts and pts[(p, w)]["helps"] and w != CONTROL] for p in PRIMARIES}
    w2 = {p: pts[(p, CONTROL)]["helps"] for p in PRIMARIES}
    md += ["## 13.5 \"Helps on a trace\" and the W2 control", ""]
    for p in PRIMARIES:
        md.append(f"- {p}: helps on {helps[p] if helps[p] else 'no trace'}; helps on W2 (control): "
                  f"{'YES -> STOP (bug or leakage)' if w2[p] else 'no'}.")
    md.append("")
    out["helps_on_trace"], out["w2_helps"] = helps, w2

    # best single fixed heuristic over the pool (information, 13.2)
    hv = {}
    for h in H:
        vals = [per_trace(base, base, caps, w, h, W) for w in POOL]
        if all(v is not None for v in vals):
            hv[h] = float(np.mean([v["value"] for v in vals]))
    best_h = max(sorted(hv), key=lambda h: hv[h])
    md += ["## Best single fixed heuristic over the pool (information, 13.2)", "",
           "| Heuristic | Mean per-trace value against the per-cell best |", "|---|---|"]
    md += [f"| {h}{' (best)' if h == best_h else ''} | {pct(v)} |" for h, v in sorted(hv.items(), key=lambda x: -x[1])]
    md.append("")
    out["fixed_heuristics"] = hv

    # best heuristic per cell, counts
    cnt = defaultdict(int)
    for w in POOL:
        for f in cells_of(base, caps, w, W):
            cnt[best_heuristic(base[(w, f, W)])[0]] += 1
    md += ["Best heuristic per pool cell (count): " + ", ".join(f"{h} {n}" for h, n in sorted(cnt.items())), ""]

    # post-model window
    md += ["## Post-model window (protocol 9)", "",
           "Miss ratio from the request where the model started (end of the training segment, 50%) to the end "
           "of the trace, seed mean, mean over sizes. The baselines were not scored on this window, so it is "
           "shown as a miss ratio next to the test-window miss ratio, with no comparison.", "",
           "| Trace | " + " | ".join(f"{p} post-model MR | {p} test MR" for p in PRIMARIES) + " |",
           "|---|" + "---|---|" * len(PRIMARIES)]
    for w in TRACES:
        cells = []
        for p in PRIMARIES:
            sizes = cells_of(base, caps, w, W)
            pm = [np.mean(list(learned[(w, f, "post_model")][p].values())) for f in sizes]
            tm = [np.mean(list(learned[(w, f, W)][p].values())) for f in sizes]
            cells += [f"{np.mean(pm):.4f}", f"{np.mean(tm):.4f}"]
        md.append(f"| {w} | " + " | ".join(cells) + " |")
    md.append("")

    # K sensitivity
    md += ["## K sensitivity (sizes 1%, 10%, 40%; sensitivity runs, not tested, 13.4)", "",
           "Mean over the pool of the per-trace value restricted to the three sizes. The primary K comes from the main runs.", "",
           "| Config | K | Pool mean | W2 | W7 | W8 | W9 |", "|---|---|---|---|---|---|---|"]
    kout = {}
    for cfg, kset in (("lr", (8, 16, 32, 64)), ("g20", (8, 16, 32, 64))):
        for k in kset:
            p = f"Learned-{cfg}-l3-K{k}"
            vals = {w: value_on(base, ks, caps, w, p, KSIZES, lambda c: best_heuristic(c)[1]) for w in TRACES}
            if any(vals[w] is None for w in POOL):
                continue
            pm = float(np.mean([vals[w] for w in POOL]))
            kout[p] = {"pool_mean": pm, **{w: vals[w] for w in TRACES}}
            md.append(f"| {cfg} | {k} | {pct(pm)} | " + " | ".join(pct(vals[w]) for w in (CONTROL,) + REPORTED) + " |")
    md.append("")
    out["k_sweep"] = kout

    # headroom: share of the best-heuristic-to-OPT gap closed (blueprint Phase 8, Phase 4 heat map)
    md += ["## Headroom closed (blueprint Phase 8: did learning close any of the gap to OPT?)", "",
           "Room = mean over sizes of (MR_best - MR_OPT) / MR_best on the test window (Unit 4 definition). "
           "Closed = mean over sizes of (MR_best - MR_p) / (MR_best - MR_OPT), seed-mean MR_p; cells with "
           "MR_best = MR_OPT are left out. Negative = the policy moved away from OPT.", "",
           "| Trace | Room | " + " | ".join(f"Closed: {p}" for p in PRIMARIES + (P_CL,)) + " |",
           "|---|---|" + "---|" * (len(PRIMARIES) + 1)]
    hr = {}
    for w in TRACES:
        sizes = cells_of(base, caps, w, W)
        room = float(np.mean([(best_heuristic(base[(w, f, W)])[1] - base[(w, f, W)]["OPT"][""])
                              / best_heuristic(base[(w, f, W)])[1] for f in sizes]))
        closed = {}
        for p in PRIMARIES + (P_CL,):
            v = []
            for f in sizes:
                b, o = best_heuristic(base[(w, f, W)])[1], base[(w, f, W)]["OPT"][""]
                if b > o:
                    v.append((b - float(np.mean(list(learned[(w, f, W)][p].values())))) / (b - o))
            closed[p] = float(np.mean(v)) if v else math.nan
        hr[w] = {"room": room, **closed}
        md.append(f"| {w} | {pct(room)} | " + " | ".join(pct(closed[p]) for p in PRIMARIES + (P_CL,)) + " |")
    md.append("")
    out["headroom"] = hr
    plot(pts, hr)
    md += ["Figure: results/unit8a/h1_per_trace.png (per-trace values, all three policies).", ""]

    # verdict
    any_overall = any(ov[p]["helps_overall"] for p in PRIMARIES)
    any_trace = any(helps[p] for p in PRIMARIES)
    if any(w2.values()):
        verdict = "STOP: a primary helps on W2 (protocol 13.5). No claim until the cause is found."
    elif any_overall:
        verdict = "H1 supported on the pool (13.4) for: " + ", ".join(p for p in PRIMARIES if ov[p]["helps_overall"])
    elif any_trace:
        verdict = ("H1 part (a) not disproved: a primary meets 13.5 on at least one trace, but neither primary "
                   "meets 13.4 on the pool.")
    else:
        verdict = ("H1 not supported: no trace outside W2 meets 13.5 for either primary (H1 part (a)), and "
                   "neither primary meets 13.4 on the pool.")
    md += ["## Rule outcome (mechanical, before interpretation)", "", verdict,
           "Pool incomplete (9 of 11 units). Object-count capacity only.", ""]
    out["verdict"] = verdict

    per_trace_json = {f"{p}|{w}": {k: v for k, v in pt.items() if k != "by_size"} | {"by_size": {str(f): x for f, x in pt["by_size"].items()}}
                      for (p, w), pt in pts.items()}
    out["per_trace"] = per_trace_json
    with open("results/unit8a/h1.json", "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2, default=str)
    with open("results/unit8a/h1_report.md", "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
