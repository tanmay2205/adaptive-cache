"""Common trace CSV format (blueprint 3.4) and its validator.

One request per line:
    timestamp_ms,session_id,key,op,size_bytes,miss_cost_ms

Conventions fixed in Unit 2 (decision-log D-047):
- The first line is the header above, exactly.
- UTF-8, '\n' line endings on every platform (so files are byte-identical on
  Windows and Linux).
- timestamp_ms: integer >= 0, never decreasing.
- session_id: non-empty; "-" means "no session information".
- key: non-empty, no comma, no quote, no whitespace.
- op: GET, SET or DELETE.
- size_bytes: integer >= 1 (DELETE may use 0).
- miss_cost_ms: decimal >= 0, written with exactly 3 digits after the point.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Iterable, Iterator, TextIO

HEADER = "timestamp_ms,session_id,key,op,size_bytes,miss_cost_ms"
OPS = ("GET", "SET", "DELETE")
NO_SESSION = "-"
DEFAULT_SIZE_BYTES = 1        # ASSUMPTION (D-047): uniform-size workloads use size 1
DEFAULT_MISS_COST_MS = 1.0    # ASSUMPTION (D-047): constant cost when none is known

_KEY_RE = re.compile(r"^[^,\"\s]+$")
_COST_RE = re.compile(r"^\d+\.\d{3}$")


@dataclass(frozen=True)
class Request:
    timestamp_ms: int
    session_id: str
    key: str
    op: str
    size_bytes: int
    miss_cost_ms: float


def format_row(r: Request) -> str:
    """Return one CSV line (with '\n'). Deterministic: same input, same bytes."""
    return (f"{r.timestamp_ms},{r.session_id},{r.key},{r.op},"
            f"{r.size_bytes},{r.miss_cost_ms:.3f}\n")


def write_trace(path: str, requests: Iterable[Request]) -> int:
    """Write header plus requests to path; return the number of requests."""
    n = 0
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(HEADER + "\n")
        for r in requests:
            f.write(format_row(r))
            n += 1
    return n


def write_lines(path: str, lines: Iterable[str]) -> int:
    """Fast path: lines are already formatted rows (each ending in '\n')."""
    n = 0
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(HEADER + "\n")
        for line in lines:
            f.write(line)
            n += 1
    return n


class TraceFormatError(ValueError):
    pass


def iter_rows(f: TextIO) -> Iterator[tuple[int, list[str]]]:
    """Yield (line_number, fields) for every data line; checks the header."""
    header = f.readline().rstrip("\n")
    if header != HEADER:
        raise TraceFormatError(f"line 1: header is {header!r}, expected {HEADER!r}")
    for i, line in enumerate(f, start=2):
        yield i, line.rstrip("\n").split(",")


def check_fields(lineno: int, fields: list[str], prev_ts: int) -> int:
    """Raise TraceFormatError if a row breaks the format; return its timestamp."""
    if len(fields) != 6:
        raise TraceFormatError(f"line {lineno}: {len(fields)} fields, expected 6")
    ts_s, sess, key, op, size_s, cost_s = fields
    if not ts_s.isdigit():
        raise TraceFormatError(f"line {lineno}: timestamp {ts_s!r} is not an integer >= 0")
    ts = int(ts_s)
    if ts < prev_ts:
        raise TraceFormatError(f"line {lineno}: timestamp {ts} < previous {prev_ts}")
    if not sess or not _KEY_RE.match(sess):
        raise TraceFormatError(f"line {lineno}: bad session_id {sess!r}")
    if not _KEY_RE.match(key):
        raise TraceFormatError(f"line {lineno}: bad key {key!r}")
    if op not in OPS:
        raise TraceFormatError(f"line {lineno}: op {op!r} not in {OPS}")
    if not size_s.isdigit():
        raise TraceFormatError(f"line {lineno}: size {size_s!r} is not an integer")
    if int(size_s) < (0 if op == "DELETE" else 1):
        raise TraceFormatError(f"line {lineno}: size {size_s} too small for {op}")
    if not _COST_RE.match(cost_s):
        raise TraceFormatError(f"line {lineno}: miss_cost {cost_s!r} needs 3 decimals")
    return ts


def validate_file(path: str, max_rows: int | None = None) -> int:
    """Check a trace file (or its first max_rows rows); return rows checked."""
    with open(path, "r", encoding="utf-8", newline="") as f:
        if "\r" in f.readline():
            raise TraceFormatError("line 1: CRLF line ending; '\n' required")
        f.seek(0)
        prev, n = 0, 0
        for lineno, fields in iter_rows(f):
            if fields and fields[-1].endswith("\r"):
                raise TraceFormatError(f"line {lineno}: CRLF line ending")
            prev = check_fields(lineno, fields, prev)
            n += 1
            if max_rows is not None and n >= max_rows:
                break
    return n
