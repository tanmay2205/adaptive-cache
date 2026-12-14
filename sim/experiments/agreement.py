"""Simulator-vs-server agreement test (protocol 11.2, blueprint Phase 6 exit).

    python -m sim.experiments.agreement run --traces A.csv B.csv C.csv \
        --out results/unit6/agreement_raw.csv
    python -m sim.experiments.agreement compare --raw results/unit6/agreement_raw.csv \
        --out results/unit6/agreement.csv

`run` starts the Go backend (one cost class of 0 ms) once, then for every
trace x size x policy x repetition starts a fresh node (16 shards, D-082,
object-count capacity, no TTL sweep), replays the trace in order with
`loadgen -mode replay` (warm-up 10%), and stops the node. Binaries are built
into a scratch folder first and stopped through their process handles.

`compare` computes the simulator's hit ratio for each cell (sim.runner, same
trace, same capacity, warm-up 0.10) and checks protocol 11.2: the mean of the
server repetitions must be within 0.5 percentage points of the simulator;
the largest single-repetition difference is reported next to it.

Learned policies (Unit 8B, D-116): give "Learned-lr" or "Learned-g20" as a
policy. Each cell loads its frozen model file (results/unit8b/models,
ml/export.py) in both the node (-policy Learned -model F -seed REP) and the
simulator (sim/policies/learned.py with the same file). Both sample at
random, so the simulator value is the mean over seeds 1-5 (protocol 10) and
the check is statistical (A4, protocol 11.2).
"""
from __future__ import annotations

import argparse
import csv
import os
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request

POLICIES = ("FIFO", "LRU", "LFU", "SIEVE", "S3-FIFO")
SIZES = (0.01, 0.10, 0.40)          # protocol 8, system sizes
SHARDS = 16                          # D-082
TOLERANCE_PP = 0.5                   # protocol 11.2
REPS = 5
LEARNED = {"Learned-lr": "lr-l3-K16", "Learned-g20": "g20-l3-K8"}   # D-112, D-116
MODELS = "results/unit8b/models"
SIM_SEEDS = (1, 2, 3, 4, 5)


def model_file(workload: str, frac: float, pol: str) -> str:
    return os.path.join(MODELS, f"{workload.removesuffix('_seed0')}__f{frac}__{LEARNED[pol]}.json")


def row_policy(pol: str) -> str:
    """Policy name written in result rows (the simulator's name)."""
    return f"Learned-{LEARNED[pol]}" if pol in LEARNED else pol


def build(bin_dir: str) -> dict[str, str]:
    out = {}
    for name in ("node", "backend", "loadgen"):
        exe = os.path.join(bin_dir, name + ".exe")
        subprocess.run(["go", "build", "-o", exe, "./cmd/" + name], cwd="cache", check=True)
        out[name] = exe
    return out


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def wait_ready(url: str, proc: subprocess.Popen, timeout: float = 15.0) -> None:
    end = time.time() + timeout
    while time.time() < end:
        if proc.poll() is not None:
            raise RuntimeError(f"process exited early: {proc.args}")
        try:
            urllib.request.urlopen(url, timeout=1).read()
            return
        except OSError:
            time.sleep(0.1)
    raise RuntimeError(f"not ready: {url}")


def start(args: list[str], url: str, log) -> subprocess.Popen:
    p = subprocess.Popen(args, stdout=log, stderr=subprocess.STDOUT)
    try:
        wait_ready(url, p)
    except Exception:
        p.terminate()
        p.wait(10)
        raise
    return p


def stop(p: subprocess.Popen) -> None:
    p.terminate()
    try:
        p.wait(10)
    except subprocess.TimeoutExpired:
        p.kill()
        p.wait(10)


def start_node(exe, bport: int, pol: str, cap: int, log, extra: list[str] = ()) -> tuple[int, subprocess.Popen]:
    """Start a node on a free port. Windows sometimes refuses a port that was
    just reported free ("forbidden by its access permissions", D-092), so try
    a fresh port up to 5 times."""
    for attempt in range(5):
        nport = free_port()
        try:
            return nport, start([exe["node"], "-addr", f"127.0.0.1:{nport}",
                                 "-backend", f"http://127.0.0.1:{bport}",
                                 "-policy", pol, "-capacity", str(cap), "-mode", "items",
                                 "-shards", str(SHARDS), "-sweep", "0", *extra],
                                f"http://127.0.0.1:{nport}/metrics", log)
        except RuntimeError:
            if attempt == 4:
                raise
            time.sleep(1)


def capacity(trace_path: str, frac: float) -> int:
    from sim.runner import capacity_for, load_trace
    return capacity_for(load_trace(trace_path), frac)


def _one(exe, bport, tp, name, frac, cap, pol, rep, part, log_path) -> float:
    """One replay: fresh node, loadgen into its own part file, node stopped.
    Each replay logs to its own file next to its part: parallel appends to one
    shared log lost lines on Windows (first full run)."""
    with open(part + ".log", "a", encoding="utf-8") as log:
        extra = []
        if pol in LEARNED:
            extra = ["-model", model_file(name, frac, pol), "-seed", str(rep)]
        nport, node = start_node(exe, bport, "Learned" if pol in LEARNED else pol, cap, log, extra)
        t0 = time.time()
        try:
            subprocess.run([exe["loadgen"], "-node", f"http://127.0.0.1:{nport}",
                            "-trace", tp, "-mode", "replay", "-warmup", "0.1",
                            "-experiment", "AGREE", "-workload", name,
                            "-policy", row_policy(pol), "-frac", str(frac), "-out", part + ".tmp",
                            "-notes", f"rep={rep};capacity={cap};shards={SHARDS}"],
                           check=True, stdout=log, stderr=subprocess.STDOUT)
            os.replace(part + ".tmp", part)
        finally:
            stop(node)
        return time.time() - t0


def run(traces: list[str], out: str, reps: int, policies, sizes, parallel: int = 1,
        interleave: bool = False) -> None:
    """Every trace x size x policy x repetition; `parallel` replays at a time
    (each in order on its own node; hit ratios do not depend on machine load).
    Each replay writes its own part file; finished parts are skipped on a
    restart; the parts are merged into `out` at the end."""
    from concurrent.futures import ThreadPoolExecutor, as_completed
    bin_dir = tempfile.mkdtemp(prefix="agreement-bin-")
    exe = build(bin_dir)
    parts_dir = out + ".parts"
    os.makedirs(parts_dir, exist_ok=True)
    log_path = out + ".log"
    jobs = []
    for tp in traces:                      # traces in the order given (longest first)
        name = os.path.basename(tp).removesuffix(".csv")
        caps = {f: capacity(tp, f) for f in sizes}
        for frac in sizes:
            for pol in policies:
                for rep in range(1, reps + 1):
                    part = os.path.join(parts_dir, f"{name}__{frac}__{pol}__{rep}.csv")
                    if not os.path.exists(part):
                        jobs.append((tp, name, frac, caps[frac], pol, rep, part))
    if interleave:   # repetition-major order (A, B, C, A, B, C, ...) so drift does not favour a policy
        jobs.sort(key=lambda j: (j[5], policies.index(j[4])))
    print(f"{len(jobs)} replays to run, {parallel} at a time", flush=True)
    with open(log_path, "a", encoding="utf-8") as log:
        bport = free_port()
        backend = start([exe["backend"], "-addr", f"127.0.0.1:{bport}", "-delays", "0s",
                         "-jitter", "0"], f"http://127.0.0.1:{bport}/stats", log)
    try:
        with ThreadPoolExecutor(parallel) as ex:
            futs = {ex.submit(_one, exe, bport, *j, log_path): j for j in jobs}
            done = 0
            for f in as_completed(futs):
                j = futs[f]
                done += 1
                print(f"[{done}/{len(jobs)}] {j[1]} {j[2]} {j[4]} rep {j[5]}: {f.result():.0f}s", flush=True)
    finally:
        stop(backend)
    rows, header = [], None
    for fn in sorted(os.listdir(parts_dir)):
        if fn.endswith(".csv"):
            with open(os.path.join(parts_dir, fn), encoding="utf-8") as f:
                r = list(csv.reader(f))
            header = r[0]
            rows += r[1:]
    with open(out, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)
    print(f"merged {len(rows)} rows into {out}")


def compare_cells(raw: str, trace_dirs: list[str], out: str) -> int:
    from sim.policies.classic import LFU, LRU
    from sim.policies.fifo import FIFO
    from sim.policies.modern import S3FIFO, SIEVE
    from sim.runner import load_trace, run as sim_run
    makers = {"FIFO": lambda c: FIFO(), "LRU": lambda c: LRU(), "LFU": lambda c: LFU(),
              "SIEVE": lambda c: SIEVE(), "S3-FIFO": lambda c: S3FIFO(c)}
    from ml.export import load_model
    from sim.policies.learned import Learned

    def learned_hr(trace, cap, wl, frac, pol) -> list[float]:
        spec = {v: k for k, v in LEARNED.items()}[pol.removeprefix("Learned-")]
        scorer, d = load_model(model_file(wl, float(frac), spec))
        out = []
        for seed in SIM_SEEDS:
            res = sim_run(trace, Learned(trace, cap, scorer, K=d["K"], seed=seed, switch_at=d["switch_at"],
                                         window=d["window_W"], name=pol), cap)
            out.append(res.hits / res.requests)
        return out
    cells: dict[tuple, list[float]] = {}
    caps: dict[tuple, int] = {}
    for r in csv.DictReader(open(raw, encoding="utf-8")):
        notes = dict(kv.split("=", 1) for kv in r["notes"].split(";") if "=" in kv)
        k = (r["workload"], r["cache_size_frac"], r["policy"])
        cells.setdefault(k, []).append(float(r["hit_ratio"]))
        caps[k] = int(notes["capacity"])
    loaded: dict[str, object] = {}
    fails = 0
    with open(out, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["workload", "cache_size_frac", "policy", "capacity", "sim_hit_ratio",
                    "server_mean", "server_min", "server_max", "reps",
                    "diff_mean_pp", "max_abs_diff_pp", "within_0.5pp"])
        for (wl, frac, pol), hrs in sorted(cells.items()):
            if wl not in loaded:
                paths = [os.path.join(d, wl + ".csv") for d in trace_dirs]
                found = [p for p in paths if os.path.exists(p)]
                if len(found) != 1:
                    raise SystemExit(f"trace {wl}: found {len(found)} of {paths}")
                loaded[wl] = load_trace(found[0])
            cap = caps[(wl, frac, pol)]
            if pol.startswith("Learned-"):
                sims = learned_hr(loaded[wl], cap, wl, frac, pol)
                sim_hr = sum(sims) / len(sims)
            else:
                res = sim_run(loaded[wl], makers[pol](cap), cap)
                sim_hr = res.hits / res.requests
            mean = sum(hrs) / len(hrs)
            diff = 100 * (mean - sim_hr)
            mx = max(abs(100 * (h - sim_hr)) for h in hrs)
            ok = abs(diff) <= TOLERANCE_PP
            fails += not ok
            w.writerow([wl, frac, pol, cap, f"{sim_hr:.6f}", f"{mean:.6f}", f"{min(hrs):.6f}",
                        f"{max(hrs):.6f}", len(hrs), f"{diff:+.3f}", f"{mx:.3f}", ok])
            print(f"{wl} {frac} {pol}: sim {sim_hr:.4f} server {mean:.4f} diff {diff:+.3f} pp {'ok' if ok else 'OUTSIDE'}")
    print(f"{fails} cell(s) outside {TOLERANCE_PP} pp")
    return 1 if fails else 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--traces", nargs="+", required=True)
    r.add_argument("--out", required=True)
    r.add_argument("--reps", type=int, default=REPS)
    r.add_argument("--policies", nargs="+", default=list(POLICIES))
    r.add_argument("--sizes", nargs="+", type=float, default=list(SIZES))
    r.add_argument("--parallel", type=int, default=1)
    r.add_argument("--interleave", action="store_true",
                   help="run repetition-major (policies alternate); for timing runs")
    c = sub.add_parser("compare")
    c.add_argument("--raw", required=True)
    c.add_argument("--trace-dir", nargs="+", required=True)
    c.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    if a.cmd == "run":
        run(a.traces, a.out, a.reps, a.policies, a.sizes, a.parallel, a.interleave)
        return 0
    return compare_cells(a.raw, a.trace_dir, a.out)


if __name__ == "__main__":
    sys.exit(main())
