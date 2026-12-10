"""Build datasets for many traces and sizes in parallel (Unit 8A).
Existing datasets (rows.csv.gz and manifest.json present) are skipped.

    python -m ml.build_datasets --sizes 0.001 0.01 0.05 0.1 0.2 0.4 --manifest-copy \
        results/unit8a/datasets TRACE...
"""
import argparse
import os
from concurrent.futures import ProcessPoolExecutor, as_completed

from ml.dataset import dataset_name, write_dataset


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("traces", nargs="+")
    ap.add_argument("--sizes", nargs="+", type=float, required=True)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", default="data/datasets")
    ap.add_argument("--manifest-copy", required=True)
    ap.add_argument("--workers", type=int, default=6)
    a = ap.parse_args()
    jobs = []
    for tp in a.traces:
        for f in a.sizes:
            d = os.path.join(a.out, dataset_name(tp, f, a.seed))
            if os.path.exists(os.path.join(d, "manifest.json")) and os.path.exists(os.path.join(d, "rows.csv.gz")):
                print(f"skip {d}", flush=True)
                continue
            jobs.append((tp, f))
    with ProcessPoolExecutor(a.workers) as ex:
        futs = [ex.submit(write_dataset, tp, f, a.seed, a.out, a.manifest_copy) for tp, f in jobs]
        for fu in as_completed(futs):
            print(fu.result(), flush=True)


if __name__ == "__main__":
    main()
