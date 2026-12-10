"""Choose the two primary learned configurations on the validation window
(protocol 13.4, P3; procedure D-111 as amended by D-112: a candidate must
have a trained model in every pool cell, so no L2 configuration qualifies
where a pool cell has no L2 boundary). Writes results/unit8a/selection.{json,md}.

    python -m sim.analysis.e2_select
"""
import glob
import json

from sim.analysis.e2_analysis import POOL, capacity, load_rows, per_trace, select, table

KS = (8, 16, 32, 64)
LABELS = ("l1", "l2", "l3")


def candidates(configs):
    # D-111 tie order: smaller K, then g20 before g50, then L1, L2, L3
    return [f"Learned-{c}-{lab}-K{k}" for k in KS for c in configs for lab in LABELS]


def main() -> None:
    base_rows = load_rows(["results/unit8a/e2_baselines.csv"])
    val_rows = load_rows([p for p in sorted(glob.glob("results/unit8a/e2_val/*.csv"))
                          if not p.endswith(".metrics.csv")])
    base, learned, caps = table(base_rows), table(val_rows), capacity(base_rows)
    no_model = {r["policy"] for r in val_rows if r["no_model"] == "1" and r["workload"] in POOL}
    out, md = {}, ["# Unit 8A primary selection (validation window, D-111) [RAN-CC]", "",
                   f"Pool ({len(POOL)} units): {', '.join(POOL)}. Seed 1. Value = mean over the pool of "
                   "the per-trace value (13.3 formula, Form A against the best heuristic, validation window).", ""]
    for fam, configs in (("LR", ["lr"]), ("GBDT", ["g20", "g50"])):
        best, ranking = select(base, learned, caps,
                               [p for p in candidates(configs) if p not in no_model])
        out[fam] = {"primary": best, "ranking": ranking}
        md += [f"## {fam}: primary = {best}", "", "| Rank | Policy | Mean per-trace value |", "|---|---|---|"]
        md += [f"| {i + 1} | {p} | {v * 100:+.2f}% |" for i, (p, v) in enumerate(ranking)]
        pts = {w: per_trace(base, learned, caps, w, best, "val") for w in POOL}
        md += ["", f"Per trace for {best}:", "", "| Trace | Value | Sizes |", "|---|---|---|"]
        md += [f"| {w} | {pt['value'] * 100:+.2f}% | {pt['n_sizes']} |" for w, pt in pts.items()]
        md.append("")
    with open("results/unit8a/selection.json", "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)
    with open("results/unit8a/selection.md", "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
