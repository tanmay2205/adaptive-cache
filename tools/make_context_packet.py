#!/usr/bin/env python3
"""
make_context_packet.py - build the context packet to give Claude at the start of a session.

Usage (run from the repo root):
    python tools/make_context_packet.py --unit 5B
    python tools/make_context_packet.py --unit 8A --run-tests
    python tools/make_context_packet.py --list

Output: .context/packet_<unit>.md   (attach this ONE file to the chat)

It slices the blueprint (never the whole thing), adds the project state files that exist,
and a live repo snapshot. It prints an approximate token count so you can see the budget.
"""
import argparse, os, re, subprocess, sys
from pathlib import Path

BLUEPRINT_DEFAULT = "docs/blueprint/PROJECT_BLUEPRINT.md"

# unit id -> settings. phase = blueprint phase number whose section is included.
# primer = Part 2 subsections to include. apps = appendices to include.
# lit = include Part 1B (positioning table). friend = include Part 1C (friend-addition decisions).
UNITS = {
    "0":  dict(phase=0,  title="Environment and fundamentals", primer=["2.5"], apps=[], lit=False, friend=False, extra=["3.5"],
               scope="Toolchain, repo skeleton, continuity files, hello server + test, hello plot, logs, this script installed."),
    "1":  dict(phase=1,  title="Literature review and experiment protocol", primer=["2.2", "2.7"], apps=["B", "D", "G"], lit=True, friend=True, extra=[],
               scope="Read papers, verified reference list, literature matrix, docs/protocol.md, related-work draft. No implementation code."),
    "2":  dict(phase=2,  title="Workloads and traces", primer=["2.3"], apps=["A"], lit=False, friend=False, extra=[],
               scope="9 synthetic generators (W1-W9), >=3 real-trace loaders, trace statistics script. Seeded and reproducible."),
    "3":  dict(phase=3,  title="Simulator, classic policies, Belady OPT", primer=["2.1", "2.2"], apps=["H"], lit=False, friend=False, extra=[],
               scope="Python simulator, FIFO/LRU/LFU/CLOCK, OPT (see AMENDMENT A1), miss-ratio curves, libCacheSim cross-check."),
    "4":  dict(phase=4,  title="Modern baselines and headroom gate", primer=["2.2"], apps=["B", "H"], lit=True, friend=False, extra=[],
               scope="SIEVE, S3-FIFO, W-TinyLFU in the simulator from paper pseudocode; validation; headroom heat map; gate decision."),
    "5A": dict(phase=5,  title="Go engine part A: store, TTL, sharding, FIFO+LRU", primer=["2.5", "2.1"], apps=["H"], lit=False, friend=False, extra=["3.5"],
               scope="Sharded store, capacity accounting, TTL, Policy interface, FIFO + LRU, sampled-eviction key structure, unit tests, race-clean."),
    "5B": dict(phase=5,  title="Go engine part B: LFU/SIEVE/S3-FIFO, golden test, benchmarks", primer=["2.2", "2.5"], apps=["H"], lit=False, friend=False, extra=[],
               scope="Port LFU/SIEVE/S3-FIFO, deterministic tie-breaking (A4), golden test vs simulator, microbenchmarks + pprof contention fix."),
    "6":  dict(phase=6,  title="Server, fake backend, load generator", primer=["2.4"], apps=["C", "H"], lit=False, friend=False, extra=[],
               scope="Node server, backend with injected latency, singleflight, open-loop loadgen with HdrHistogram, sim-vs-server agreement."),
    "7":  dict(phase=7,  title="Telemetry and dataset pipeline", primer=["2.7"], apps=["H"], lit=False, friend=False, extra=[],
               scope="Non-blocking telemetry logger, features, labels, time-based split, leakage tests, dataset versioning."),
    "8A": dict(phase=8,  title="Learned eviction part A: models and simulator evaluation", primer=["2.7"], apps=["C", "H"], lit=True, friend=False, extra=[],
               scope="LogReg + GBDT, learned policy in simulator (sampled eviction), cache-level arm, cost measurement, H1 conclusion."),
    "8B": dict(phase=8,  title="Learned eviction part B: export and Go integration", primer=["2.7"], apps=["H"], lit=False, friend=False, extra=[],
               scope="Model JSON export, Go loader/evaluator, equality test (Python vs Go), learned policy in Go, system-vs-simulator comparison."),
    "9":  dict(phase=9,  title="Safety guard and fallback", primer=[], apps=["C", "H"], lit=False, friend=False, extra=[],
               scope="Failure fallback, shadow simulation on sampled keys, guard controller with hysteresis, fault injection, overhead, worst-case."),
    "10": dict(phase=10, title="Predictive prefetching", primer=["2.8"], apps=["A", "C", "H"], lit=False, friend=True, extra=[],
               scope="Per-session Markov predictor, prefetch engine (sim then Go), adaptive limit, honest positive and negative cases."),
    "11A": dict(phase=11, title="Value score part A: design, calibration, Modes A/B/B'", primer=["2.7", "2.8"], apps=["A", "C", "H"], lit=True, friend=True, extra=[],
               scope="docs/design-value-score.md, calibration, Mode A, Mode B, Mode B' (sim then Go). OPTIONAL TIER 3."),
    "11B": dict(phase=11, title="Value score part B: experiments, ablation, auto-switch", primer=["2.7"], apps=["A", "C", "D", "H"], lit=False, friend=True, extra=[],
               scope="Experiment block E6, V-term ablation, optional auto-switch. OPTIONAL TIER 3."),
    "12": dict(phase=12, title="Distributed layer", primer=["2.6"], apps=["C", "H"], lit=False, friend=False, extra=[],
               scope="Hash ring + tests, router, static membership + health checks, docker-compose, netem, scaling + rebalance experiments."),
    "13": dict(phase=13, title="Replication, fault tolerance, cross-node patterns", primer=["2.6", "2.8"], apps=["C", "E", "H"], lit=False, friend=True, extra=[],
               scope="Primary/replica async replication, chaos script, failure timelines, optional hint-sharing."),
    "14": dict(phase=14, title="Full evaluation", primer=["2.7"], apps=["B", "C", "D", "E", "H"], lit=True, friend=False, extra=[],
               scope="Run the pre-registered experiment matrix for the components that exist (A2), statistics, robustness, overhead, artifact."),
    "15": dict(phase=15, title="Observability and demo", primer=[], apps=["C"], lit=False, friend=False, extra=[],
               scope="Prometheus metrics, Grafana dashboard, 10-minute demo script, recorded backup, one-command quick start."),
    "16": dict(phase=16, title="Paper, report, repo, defense preparation", primer=[], apps=["D", "E", "F", "G"], lit=True, friend=True, extra=[],
               scope="Paper draft, report, repo polish, viva/interview pack."),
}
ORDER = list(UNITS.keys())


def parse_sections(text):
    """Split markdown into sections starting at '# ' or '## ' headings."""
    secs, cur = [], None
    for line in text.splitlines():
        m = re.match(r"^(#{1,2}) (.*)$", line)
        if m:
            cur = {"level": len(m.group(1)), "heading": line, "lines": [line]}
            secs.append(cur)
        elif cur is not None:
            cur["lines"].append(line)
    return secs


def part(secs, prefix):
    """A level-1 section whose heading starts with prefix, plus its level-2 children."""
    out, on = [], False
    for s in secs:
        if s["level"] == 1:
            on = s["heading"].startswith("# " + prefix)
        if on:
            out.append(s)
    return out


def sub(secs, prefix):
    return [s for s in secs if s["level"] == 2 and s["heading"].startswith("## " + prefix)]


def text_of(sections):
    return "\n".join("\n".join(s["lines"]).rstrip() + "\n" for s in sections)


def read(path, tail=None, head=None):
    p = Path(path)
    if not p.exists():
        return None
    t = p.read_text(encoding="utf-8", errors="replace").splitlines()
    if tail and len(t) > tail:
        t = ["...(older lines omitted; see file)..."] + t[-tail:]
    if head and len(t) > head:
        t = t[:head] + ["...(truncated; see file)..."]
    return "\n".join(t)


def run(cmd, cwd=None, timeout=300):
    try:
        r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout)
        return (r.stdout + r.stderr).strip()
    except Exception as e:  # noqa
        return f"(could not run {' '.join(cmd)}: {e})"


def tree(root, depth=3):
    skip = {".git", "data", "node_modules", "__pycache__", ".venv", "venv", ".context", ".pytest_cache"}
    lines = []
    root = Path(root)
    for dp, dn, fn in os.walk(root):
        rel = Path(dp).relative_to(root)
        d = len(rel.parts)
        dn[:] = sorted(x for x in dn if x not in skip)
        if d >= depth:
            dn[:] = []
        indent = "  " * d
        if d > 0:
            lines.append(f"{indent[:-2]}{rel.name}/")
        for f in sorted(fn)[:25]:
            lines.append(f"{indent}{f}")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--unit")
    ap.add_argument("--blueprint", default=BLUEPRINT_DEFAULT)
    ap.add_argument("--run-tests", action="store_true")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--out", default=None)
    a = ap.parse_args()

    if a.list or not a.unit:
        for k in ORDER:
            print(f"{k:>4}  phase {UNITS[k]['phase']:>2}  {UNITS[k]['title']}")
        return
    u = a.unit.upper()
    if u not in UNITS:
        sys.exit(f"Unknown unit {a.unit}. Use --list.")
    cfg = UNITS[u]
    bp = Path(a.blueprint)
    if not bp.exists():
        sys.exit(f"Blueprint not found at {bp}. Use --blueprint PATH.")
    secs = parse_sections(bp.read_text(encoding="utf-8"))

    out, manifest = [], []

    def add(title, body, note=""):
        if body and body.strip():
            out.append(f"\n\n<<<<< {title} >>>>>\n{body.strip()}\n")
            manifest.append(f"- {title}{(' ' + note) if note else ''}")

    # 1. project rules, state (live files)
    add("docs/CLAUDE_RULES.md (always-on behaviour rules)", read("docs/CLAUDE_RULES.md"))
    add("docs/AMENDMENTS.md (approved deviations from blueprint; OVERRIDE the blueprint)", read("docs/AMENDMENTS.md"))
    add("docs/STATE.md (current project state)", read("docs/STATE.md"))
    add("docs/decision-log.md (recent decisions)", read("docs/decision-log.md", tail=80))
    add("results/KEY_RESULTS.md (confirmed numbers + claim status)", read("results/KEY_RESULTS.md", tail=120))
    add("results/ENVIRONMENT.md", read("results/ENVIRONMENT.md", head=30))
    cps = sorted(Path("docs/checkpoints").glob("*.md")) if Path("docs/checkpoints").exists() else []
    if cps:
        add(f"LAST CHECKPOINT: {cps[-1].name}", read(cps[-1], head=120))
    if cfg["lit"] or u in ("1", "4", "8A", "16"):
        add("docs/REFERENCES.md (verified references)", read("docs/REFERENCES.md", head=120))

    # 2. blueprint slice
    bs = []
    bs += sub(secs, "0.2")
    bs += [s for s in part(secs, "PART 1.")]
    if cfg["friend"]:
        bs += part(secs, "PART 1C")
    bs += part(secs, "PART 1D")
    if cfg["lit"]:
        bs += part(secs, "PART 1B")
    for p in cfg["primer"]:
        bs += sub(secs, p)
    bs += sub(secs, "3.1") + sub(secs, "3.2") + sub(secs, "3.3") + sub(secs, "3.4")
    for p in cfg["extra"]:
        bs += sub(secs, p)
    bs += sub(secs, f"PHASE {cfg['phase']}.")
    for ap_ in sorted(set(cfg["apps"] + ["C"])):
        bs += sub(secs, f"Appendix {ap_}.")
    add(f"BLUEPRINT SLICE for unit {u} (authoritative; read-only)", text_of(bs))

    # 3. unit scope + boundary
    idx = ORDER.index(u)
    nxt = ORDER[idx + 1] if idx + 1 < len(ORDER) else None
    boundary = f"CURRENT UNIT: {u} - {cfg['title']} (blueprint Phase {cfg['phase']})\nUNIT SCOPE: {cfg['scope']}\n"
    if u.endswith("B") or u.endswith("A"):
        boundary += "NOTE: this unit is one half of a split blueprint phase. Implement ONLY this unit's scope; the other half is a separate unit.\n"
    if nxt:
        n = UNITS[nxt]
        boundary += f"NEXT UNIT (DO NOT IMPLEMENT): {nxt} - {n['title']}\n"
    boundary += "All other phases are intentionally omitted from this packet. Do not assume their content; ask me if you need it.\n"
    add("UNIT BOUNDARY", boundary)

    # 4. repo snapshot
    snap = ["# repo tree (depth 3)", tree("."), "", "# git log -15", run(["git", "log", "--oneline", "-15"]),
            "", "# git status --short", run(["git", "status", "--short"]), "", "# git tags", run(["git", "tag", "--list"])]
    if a.run_tests:
        if Path("cache/go.mod").exists():
            snap += ["", "# go test ./... (tail)", "\n".join(run(["go", "test", "./..."], cwd="cache").splitlines()[-30:])]
        if Path("sim").exists():
            snap += ["", "# pytest (tail)", "\n".join(run([sys.executable, "-m", "pytest", "-q", "sim"]).splitlines()[-20:])]
    add("REPO SNAPSHOT (live)", "\n".join(snap))

    header = (f"# CONTEXT PACKET - unit {u}: {cfg['title']}\n"
              "Generated by tools/make_context_packet.py. Source-of-truth order: AMENDMENTS > BLUEPRINT SLICE > decision-log > STATE > chat.\n"
              "MANIFEST:\n" + "\n".join(manifest))
    full = header + "".join(out)
    Path(".context").mkdir(exist_ok=True)
    dest = Path(a.out or f".context/packet_{u}.md")
    dest.write_text(full, encoding="utf-8")
    words = len(full.split())
    print(f"wrote {dest}  ({len(full):,} chars, ~{int(len(full)/4):,} tokens, {words:,} words)")
    for m in manifest:
        print(m)
    if len(full) / 4 > 14000:
        print("WARNING: packet is over ~14k tokens. Trim decision-log/KEY_RESULTS or archive old checkpoints.")


if __name__ == "__main__":
    main()
