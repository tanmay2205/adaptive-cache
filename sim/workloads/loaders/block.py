"""R2 (MSR Cambridge) and R3 (Tencent CBS) loaders: block I/O -> common format.

FORMAT STATUS: UNVERIFIED against the original SNIA files (the SNIA IOTTA pages
showed a human-verification page on 2026-12-08). Field lists below come from a
SECONDARY source, github.com/cacheMon/cache_dataset README (read 2026-12-08):
- MSR: Timestamp (Windows filetime), Hostname, DiskNumber, Type ("Read" or
  "Write"), Offset (bytes), Size (bytes), ResponseTime.
- Tencent CBS: Timestamp (Unix seconds), Offset, Size, IOType (0 read, 1 write),
  VolumeID. Offset/Size are 512-byte sectors in the original release; the
  cacheMon copy says offsets were converted to bytes; Size unit unclear.
So the offset and size units of Tencent files are REQUIRED arguments, and the
first lines of a downloaded file must be checked by hand on download day.

Block mapping (protocol 5.2, decision D-051, ASSUMPTIONS):
- block size 4096 bytes; key = "<volume>:<block number>";
- a request covering blocks b0..b1 becomes one request per block, in order,
  with the same timestamp; size_bytes = 4096 for each;
- Read/0 -> GET, Write/1 -> SET; miss_cost_ms = 1.000; session_id = "-".
- MSR volume = "<Hostname>_<DiskNumber>"; MSR time: filetime ticks assumed to
  be 100 ns (Windows FILETIME definition; not confirmed by the source read), so
  ms = ticks // 10_000. Time is used for ordering only (protocol 6.6).
- Lines whose first field is not an integer (a header) are skipped; anything
  else malformed stops the loader.
"""
from __future__ import annotations

import argparse
from typing import Iterable, Iterator

from ..trace_format import write_lines
from .twitter import LoaderError, safe_key

BLOCK = 4096
SECTOR = 512


def _blocks(offset: int, size: int) -> range:
    if offset < 0 or size < 0:
        raise LoaderError("negative offset or size")
    first = offset // BLOCK
    last = (offset + max(size, 1) - 1) // BLOCK
    return range(first, last + 1)


def _emit(ms: int, volume: str, offset: int, size: int, op: str) -> Iterator[str]:
    for b in _blocks(offset, size):
        yield f"{ms},-,{volume}:{b},{op},{BLOCK},1.000\n"


def _check_time(n: int, ms: int, prev: int) -> int:
    if ms < prev:
        raise LoaderError(f"source line {n}: timestamp goes backwards")
    return ms


def msr_lines(src: Iterable[str]) -> Iterator[str]:
    prev = None
    for n, raw in enumerate(src, start=1):
        p = raw.strip().split(",")
        if p == [""]:
            continue
        if not p[0].strip().isdigit():
            if n == 1:
                continue            # header line
            raise LoaderError(f"source line {n}: timestamp {p[0]!r} not an integer")
        if len(p) != 7:
            raise LoaderError(f"source line {n}: {len(p)} fields, expected 7")
        ts, host, disk, typ, off, size, _rt = (x.strip() for x in p)
        op = {"read": "GET", "write": "SET"}.get(typ.lower())
        if op is None:
            raise LoaderError(f"source line {n}: unknown type {typ!r}")
        ms = int(ts) // 10_000
        if prev is None:
            prev = ms
        prev = _check_time(n, ms, prev)
        yield from _emit(ms, safe_key(f"{host}_{disk}"), int(off), int(size), op)


def tencent_lines(src: Iterable[str], offset_unit: str, size_unit: str) -> Iterator[str]:
    mult = {"sectors": SECTOR, "bytes": 1}
    if offset_unit not in mult or size_unit not in mult:
        raise LoaderError("offset_unit and size_unit must be 'sectors' or 'bytes'")
    prev = 0
    for n, raw in enumerate(src, start=1):
        p = raw.strip().split(",")
        if p == [""]:
            continue
        if not p[0].strip().isdigit():
            if n == 1:
                continue
            raise LoaderError(f"source line {n}: timestamp {p[0]!r} not an integer")
        if len(p) != 5:
            raise LoaderError(f"source line {n}: {len(p)} fields, expected 5")
        ts, off, size, iot, vol = (x.strip() for x in p)
        op = {"0": "GET", "1": "SET"}.get(iot)
        if op is None:
            raise LoaderError(f"source line {n}: unknown IOType {iot!r}")
        prev = _check_time(n, int(ts) * 1000, prev)
        yield from _emit(prev, safe_key(vol), int(off) * mult[offset_unit],
                         int(size) * mult[size_unit], op)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="block trace -> common CSV")
    ap.add_argument("kind", choices=["msr", "tencent"])
    ap.add_argument("src")
    ap.add_argument("dst")
    ap.add_argument("--offset-unit", choices=["sectors", "bytes"])
    ap.add_argument("--size-unit", choices=["sectors", "bytes"])
    a = ap.parse_args(argv)
    with open(a.src, "r", encoding="utf-8", newline="") as f:
        if a.kind == "msr":
            n = write_lines(a.dst, msr_lines(f))
        else:
            if not (a.offset_unit and a.size_unit):
                ap.error("tencent needs --offset-unit and --size-unit (see module doc)")
            n = write_lines(a.dst, tencent_lines(f, a.offset_unit, a.size_unit))
    print(f"wrote {n} block requests to {a.dst}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
