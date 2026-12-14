"""Summarise results/unit8a/test_metrics.csv and gbdt_importance.csv into
results/unit8a/test_metrics_summary.txt (information only: the decision metric
is miss ratio, blueprint Phase 8).

    python -m sim.analysis.e2_metrics_summary
"""
import pandas as pd

OUT = "results/unit8a/test_metrics_summary.txt"


def main() -> None:
    m = pd.read_csv("results/unit8a/test_metrics.csv")
    lines = [f"rows with no model: {int(m.no_model.sum())}"]
    m = m[m.no_model == 0]
    lines += ["", "AUC of the L3 keep score against L1 (label reused within H), by config and segment, over cells:",
              m.groupby(["config", "segment"]).auc.agg(["mean", "median", "min", "max", "count"]).round(3).to_string(),
              "", "Cells with no AUC (single-class L1 in the segment):",
              m[m.auc.isna()][["workload", "cache_size_frac", "config", "segment"]].to_string(index=False),
              "", "Mean AUC per trace (over sizes):",
              m.pivot_table(index="workload", columns=["config", "segment"], values="auc").round(3).to_string(),
              "", "Test AUC < 0.6 outside W2:",
              m[(m.segment == "test") & (m.auc < 0.6) & (m.workload != "W2_uniform")][
                  ["workload", "cache_size_frac", "config", "auc"]].round(3).to_string(index=False)]
    imp = pd.read_csv("results/unit8a/gbdt_importance.csv")
    f = imp.columns[3:]
    share = imp[f].div(imp[f].sum(axis=1), axis=0)
    lines += ["", f"GBDT (g20, L3) gain importance, share of total gain, mean over {len(imp)} cells (%):",
              (share.mean().sort_values(ascending=False) * 100).round(1).to_string()]
    open(OUT, "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
