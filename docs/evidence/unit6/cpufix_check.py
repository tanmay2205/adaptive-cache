"""End-to-end check of the D-098 CPU fix: a short open-loop run (W1, 20,000
requests at 2,000/s) and compare the loadgen's cpu_pct (node /metrics,
now the OS count) with PowerShell's TotalProcessorTime for the node process.
usage: python docs/evidence/unit6/cpufix_check.py OUT_CSV"""
import csv, os, subprocess, sys, tempfile, time
sys.path.insert(0, os.getcwd())
from sim.experiments.agreement import build, free_port, start, start_node, stop
from sim.experiments.latency import DELAYS, JITTER

def os_cpu(pid):
    return float(subprocess.run(["powershell", "-NoProfile", "-Command",
        f"(Get-Process -Id {pid}).TotalProcessorTime.TotalSeconds"],
        capture_output=True, text=True, check=True).stdout)

out = sys.argv[1]
exe = build(tempfile.mkdtemp(prefix="cpufix-"))
log = open(out + ".log", "a", encoding="utf-8")
bport = free_port()
be = start([exe["backend"], "-addr", f"127.0.0.1:{bport}", "-delays", DELAYS, "-jitter", JITTER],
           f"http://127.0.0.1:{bport}/stats", log)
try:
    for rep in range(3):
        nport, node = start_node(exe, bport, "LRU", 6543, log)
        try:
            c0, t0 = os_cpu(node.pid), time.time()
            subprocess.run([exe["loadgen"], "-node", f"http://127.0.0.1:{nport}", "-trace",
                            "data/workloads/run1/W1_zipf_a1.0_seed0.csv", "-mode", "open",
                            "-rate", "2000", "-workers", "512", "-limit", "20000", "-warmup", "0.1",
                            "-experiment", "CPUCHECK", "-workload", "W1", "-policy", "LRU",
                            "-frac", "0.1", "-out", out, "-notes", f"rep={rep}"],
                           check=True, stdout=log, stderr=subprocess.STDOUT)
            c1, t1 = os_cpu(node.pid), time.time()
        finally:
            stop(node)
        print(f"rep {rep}: powershell node CPU over whole window {100*(c1-c0)/(t1-t0):.1f}%")
finally:
    stop(be)
for r in csv.DictReader(open(out, encoding="utf-8")):
    print(r["notes"].split(";rep=")[-1], "loadgen cpu_pct", r["cpu_pct"], "p50", r["p50"])
