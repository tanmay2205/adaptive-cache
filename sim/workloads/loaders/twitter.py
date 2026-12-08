"""R1 loader: Twitter Twemcache traces (OSDI 2020) -> common trace format.

Source format (github.com/twitter/cache-trace README, read 2026-12-08):
plain-text comma-separated columns, no header, in this order:
  timestamp (seconds), anonymized key, key size (bytes), value size (bytes),
  client id, operation (get/gets/set/add/replace/cas/append/prepend/delete/
  incr/decr), TTL (0 for non-write requests).

Mapping (decision D-051, all ASSUMPTIONS unless stated):
- timestamp_ms = timestamp * 1000 (source unit is seconds; order kept).
- session_id = "c" + client id. A session PROXY only; not validated, so prefetch
  results on R1 stay exploratory (protocol 5.3).
- key = the anonymized key; characters outside the common format's allowed set
  (comma, quote, whitespace) are percent-encoded so they cannot break the CSV.
- op: get, gets -> GET; set, add, replace, cas, append, prepend, incr, decr ->
  SET; delete -> DELETE.
- size_bytes = key size + value size, at least 1 for GET/SET. Requests with
  value size 0 on a GET keep size = key size (the trace gives no object size).
- miss_cost_ms = 1.000 (no cost in the trace; protocol 5.3).
- TTL is dropped (protocol 6.6).
"""
from __future__ import annotations

import argparse
import sys
from typing import Iterable, Iterator, TextIO

from ..trace_format import write_lines

OP_MAP = {"get": "GET", "gets": "GET", "set": "SET", "add": "SET",
          "replace": "SET", "cas": "SET", "append": "SET", "prepend": "SET",
          "incr": "SET", "decr": "SET", "delete": "DELETE"}


def safe_key(k: str) -> str:
    out = []
    for ch in k:
        if ch in ',"%' or ch.isspace():
            out.append("%{:02X}".format(ord(ch)))
        else:
            out.append(ch)
    return "".join(out)


class LoaderError(ValueError):
    pass


def convert_lines(src: Iterable[str]) -> Iterator[str]:
    prev_ms = 0
    for n, raw in enumerate(src, start=1):
        line = raw.rstrip("\r\n")
        if not line:
            continue
        parts = line.split(",")
        if len(parts) != 7:
            raise LoaderError(f"source line {n}: {len(parts)} fields, expected 7")
        ts, key, ksize, vsize, client, op, _ttl = parts
        op_out = OP_MAP.get(op.strip().lower())
        if op_out is None:
            raise LoaderError(f"source line {n}: unknown operation {op!r}")
        ms = int(ts) * 1000
        if ms < prev_ms:
            raise LoaderError(f"source line {n}: timestamp goes backwards")
        prev_ms = ms
        size = int(ksize) + int(vsize)
        if op_out != "DELETE":
            size = max(size, 1)
        yield f"{ms},c{safe_key(client)},{safe_key(key)},{op_out},{size},1.000\n"


def convert(src: TextIO, dst_path: str) -> int:
    return write_lines(dst_path, convert_lines(src))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Twitter cache-trace -> common CSV")
    ap.add_argument("src", help="decompressed cluster file, or - for stdin")
    ap.add_argument("dst")
    a = ap.parse_args(argv)
    if a.src == "-":
        n = convert(sys.stdin, a.dst)
    else:
        with open(a.src, "r", encoding="utf-8", newline="") as f:
            n = convert(f, a.dst)
    print(f"wrote {n} requests to {a.dst}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
