"""How often does protocol 12.4 give an L2 boundary? For each trace and size,
run Belady-size on the training segment (first 50%) at the protocol 8 capacity (fraction of the whole trace's unique objects) and report B, the number
of recorded evictions (victim has a future request inside the segment), and
all evictions after warm-up. usage: python docs/evidence/unit7/l2_coverage.py TRACE..."""
import math, sys, os
sys.path.insert(0, os.getcwd())
from sim.runner import load_trace, Trace, footprint, run
from sim.policies.belady_size import BeladySize
from ml.labels import l2_boundary

for path in sys.argv[1:]:
    tr = load_trace(path)
    N = len(tr); n = N // 2
    seg = Trace(tr.keys[:n], tr.ops[:n], tr.sizes[:n], tr.costs[:n])
    fp = footprint(tr)  # protocol 8: fraction of the prepared trace's footprint
    for frac in (0.01, 0.10, 0.40):
        cap = max(1, math.ceil(frac * fp))
        B, cnt = l2_boundary(seg, cap, warm_start=math.floor(0.1 * N))
        ev = run(seg, BeladySize(seg), cap, warmup=(math.floor(0.1 * N) / n)).evictions
        print(f"{os.path.basename(path)} frac={frac} cap={cap}: B={B} recorded={cnt} "
              f"evictions_after_warmup={ev}" + (f" B/cap={B/cap:.3f}" if B else ""), flush=True)
