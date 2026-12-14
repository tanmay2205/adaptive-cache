"""Write results/unit8a/cost_table.md from results/unit8a/e2_cost.csv
(median over the 5 repetitions, with min and max).

    python -m sim.analysis.e2_cost_table
"""
import pandas as pd

IN, OUT = "results/unit8a/e2_cost.csv", "results/unit8a/cost_table.md"


def main() -> None:
    d = pd.read_csv(IN)
    g = d.groupby(["workload", "cache_size_frac", "policy"], sort=True)
    md = ["# Unit 8A cost table: simulator side [RAN-CC]", "",
          "Python simulator on the owner's laptop (results/ENVIRONMENT.md, 2026-12-14 10:21). Requests [a, a + 100,000) "
          "after the model takes over at a (end of the training segment). Median over 5 repetitions (seeds 1-5), "
          "[min, max] over repetitions. Score = one model call on the K candidates' feature rows. "
          "Eviction = the whole decision (sample K keys, compute features, score, argmin). Throughput loss = "
          "1 - (S3-FIFO time / learned time) on the same requests: the fallback with no model (13.6). "
          "These are not the Go system's numbers and are not judged against the H4 limits of 13.6 (system, E3, Unit 8B).", "",
          "| Trace | Size | Policy | Model bytes | Score us (median) | Eviction us (median) [min, max] | Eviction us p99 | "
          "Sim req/s learned | Sim req/s S3-FIFO | Throughput loss [min, max] | Feature keys | Feature MB |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for (w, f, p), x in g:
        md.append(f"| {w} | {f:g} | {p} | {x.model_bytes.iloc[0]} | {x.score_us_median.median():.1f} | "
                  f"{x.evict_us_median.median():.1f} [{x.evict_us_median.min():.1f}, {x.evict_us_median.max():.1f}] | "
                  f"{x.evict_us_p99.median():.1f} | {x.learned_req_per_s.median():,.0f} | {x.s3fifo_req_per_s.median():,.0f} | "
                  f"{x.throughput_loss_pct.median():.1f}% [{x.throughput_loss_pct.min():.1f}, {x.throughput_loss_pct.max():.1f}] | "
                  f"{int(x.feature_keys.median()):,} | {x.feature_bytes.median() / 2**20:.1f} |")
    md += ["", "Feature MB = deep size (sys.getsizeof) of the Python feature state at a + 100,000; it holds every key "
           "seen so far (ml/features.FeatureState drops a key only on DELETE).", ""]
    open(OUT, "w", encoding="utf-8", newline="\n").write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
