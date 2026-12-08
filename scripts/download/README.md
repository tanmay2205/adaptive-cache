# Real-trace downloads (R1 to R3)

Trace data is never committed (protocol 5.2). Nothing here has been run yet [NOT-RUN].
On download day: re-read each licence, record the date, and paste the first 5 lines
of each raw file into docs/evidence/ so the loader's assumed format can be checked.

| ID | Source | How to get it | Loader |
|---|---|---|---|
| R1 | Twitter Twemcache (CC BY 4.0) | `powershell -File scripts/download/download_twitter.ps1 -Cluster N` | `python -m sim.workloads.loaders.twitter RAW OUT.csv` |
| R2 | MSR Cambridge (SNIA licence) | Accept the SNIA Trace Data Files Download License in your browser at https://iotta.snia.org/traces/block-io/388, download into `data/raw/msr/`. A converted copy is listed at https://s3.amazonaws.com/cache-datasets/index.html (folder cache_dataset_txt/2008_msr/); check its terms before use. | `python -m sim.workloads.loaders.block msr RAW OUT.csv` |
| R3 | Tencent CBS (SNIA licence) | Same procedure at https://iotta.snia.org/traces/parallel/27917, into `data/raw/tencent/`. Converted copy: cache_dataset_txt/2020_tencentBlock/ at the S3 index above. | `python -m sim.workloads.loaders.block tencent RAW OUT.csv --offset-unit U --size-unit U` |

Then sample each prepared file: `python -m sim.workloads.sampling OUT.csv OUT_sampled.csv`
(writes a manifest; a trace below 100,000 unique objects is rejected, protocol 6.4).

## Open before any policy runs (protocol 5.2)
- Which Twitter cluster(s), MSR volume(s) and Tencent file(s) to use, with the reason
  written down first. Choose by trace statistics (size, unique objects), never by miss ratio.
- R2 and R3 formats are UNVERIFIED against the original files (SNIA pages showed a
  human-verification page). Units for Tencent offset/size must be confirmed from the
  first lines of the file you download (sectors in the original release per the
  secondary source; the converted copy may use bytes).
- MSR filetime unit assumed to be 100 ns; confirm.
