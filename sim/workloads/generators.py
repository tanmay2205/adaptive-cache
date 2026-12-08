"""Seeded synthetic workload generators. Part 1: shared helpers, W1, W2.

Every generator returns an iterator of formatted trace lines. Determinism:
numpy's PCG64 Generator seeded with SeedSequence([seed, stream_id]); the same
numpy version (pinned in requirements.txt) gives the same bytes.
Timestamps are the request index in ms (ASSUMPTION, D-048): synthetic traces
have no real clock, and replay is in request order (protocol 6.6).
"""
from __future__ import annotations

from typing import Iterator, Sequence

import numpy as np

from . import params as P
from .trace_format import DEFAULT_MISS_COST_MS, DEFAULT_SIZE_BYTES, NO_SESSION

STREAM = {"W1": 1, "W2": 2, "W3": 3, "W4": 4, "W5": 5, "W6": 6, "W7": 7, "W8": 8, "W9": 9}


def rng_for(workload: str, seed: int, extra: int = 0) -> np.random.Generator:
    return np.random.default_rng(np.random.SeedSequence([seed, STREAM[workload], extra]))


def zipf_ranks(rng: np.random.Generator, n_items: int, alpha: float, n: int) -> np.ndarray:
    """Draw n ranks in [0, n_items) with P(rank r) proportional to (r+1)^-alpha.

    Inverse-CDF sampling over a finite universe (numpy's zipf() needs
    alpha > 1 and is unbounded, so it does not fit alpha 0.6 to 1.0).
    """
    weights = np.arange(1, n_items + 1, dtype=np.float64) ** (-alpha)
    cdf = np.cumsum(weights)
    cdf /= cdf[-1]
    idx = np.searchsorted(cdf, rng.random(n), side="right")
    return np.minimum(idx, n_items - 1)


def uniform_lines(keys: Sequence[str], sessions: Sequence[str] | None = None) -> Iterator[str]:
    """Format lines for uniform-size, default-cost requests in order."""
    tail = f",GET,{DEFAULT_SIZE_BYTES},{DEFAULT_MISS_COST_MS:.3f}\n"
    for i, k in enumerate(keys):
        s = NO_SESSION if sessions is None else sessions[i]
        yield f"{i},{s},{k}{tail}"


def key_names(prefix: str, ids: np.ndarray) -> list[str]:
    return [f"{prefix}{i}" for i in ids.tolist()]


def gen_w1(alpha: float, seed: int = P.SEED, n: int = P.N_REQUESTS,
           universe: int = P.UNIVERSE) -> Iterator[str]:
    """W1 Zipf(alpha). Popularity rank -> key id via a seeded permutation, so the
    most popular key is not simply k0."""
    rng = rng_for("W1", seed, int(round(alpha * 100)))
    ranks = zipf_ranks(rng, universe, alpha, n)
    perm = rng.permutation(universe)
    return uniform_lines(key_names("k", perm[ranks]))


def gen_w2(seed: int = P.SEED, n: int = P.N_REQUESTS,
           universe: int = P.UNIVERSE) -> Iterator[str]:
    """W2 uniform random over the universe (control workload)."""
    rng = rng_for("W2", seed)
    return uniform_lines(key_names("k", rng.integers(0, universe, size=n)))


# ---------------------------------------------------------------- W3 to W6

def w3_loop_len(n: int, bg_fraction: float, cache_frac: float = 0.10,
                excess: float = 1.10) -> int:
    """Loop length L with L = excess * cache_frac * (L + B), B = bg_fraction * n."""
    b = bg_fraction * n
    k = excess * cache_frac
    return int(np.ceil(k * b / (1.0 - k)))


def gen_w3(seed: int = P.SEED, n: int = P.N_REQUESTS,
           loop_keys: int = P.W3_LOOP_KEYS,
           bg_fraction: float = P.W3_BACKGROUND_FRACTION) -> Iterator[str]:
    """W3 loop: keys L0..L{loop_keys-1} repeated in order; exactly
    round(bg_fraction*n) positions, chosen at random, hold one-time keys b0, b1..."""
    rng = rng_for("W3", seed)
    n_bg = int(round(bg_fraction * n))
    is_bg = np.zeros(n, dtype=bool)
    is_bg[rng.permutation(n)[:n_bg]] = True
    keys, j, m = [], 0, 0
    for flag in is_bg.tolist():
        if flag:
            keys.append(f"b{m}")
            m += 1
        else:
            keys.append(f"L{j % loop_keys}")
            j += 1
    return uniform_lines(keys)


def gen_w4(seed: int = P.SEED, n: int = P.N_REQUESTS, hot_keys: int = P.W4_HOT_KEYS,
           hot_run: int = P.W4_HOT_RUN, scan_run: int = P.W4_SCAN_RUN) -> Iterator[str]:
    """W4 scan-polluted: cycles of hot_run uniform requests to h0..h{hot_keys-1},
    then scan_run never-repeated keys s0, s1, ... in sequence."""
    rng = rng_for("W4", seed)
    keys: list[str] = []
    c = 0
    while len(keys) < n:
        keys.extend(key_names("h", rng.integers(0, hot_keys, size=hot_run)))
        keys.extend(f"s{c * scan_run + j}" for j in range(scan_run))
        c += 1
    return uniform_lines(keys[:n])


def gen_w5(seed: int = P.SEED, n: int = P.N_REQUESTS, universe: int = P.UNIVERSE,
           alpha: float = P.W5_ALPHA, phase: int = P.W5_PHASE) -> Iterator[str]:
    """W5 popularity shift: Zipf(alpha); every `phase` requests a new random
    permutation maps popularity ranks to keys, so the hot set changes."""
    rng = rng_for("W5", seed)
    ids = []
    for start in range(0, n, phase):
        length = min(phase, n - start)
        perm = rng.permutation(universe)
        ids.append(perm[zipf_ranks(rng, universe, alpha, length)])
    return uniform_lines(key_names("k", np.concatenate(ids)))


def gen_w6(seed: int = P.SEED, n: int = P.N_REQUESTS, universe: int = P.UNIVERSE,
           alpha: float = P.W6_ALPHA, bursts: int = P.W6_BURSTS,
           first: int = P.W6_FIRST_BURST, gap: int = P.W6_BURST_GAP,
           length: int = P.W6_BURST_LEN, burst_keys: int = P.W6_BURST_KEYS,
           share: float = P.W6_BURST_SHARE,
           burst_alpha: float = P.W6_BURST_ALPHA) -> Iterator[str]:
    """W6 viral bursts: Zipf(alpha) background; in burst window b, each request
    goes with probability `share` to fresh keys v{b}_0..v{b}_{burst_keys-1}
    (Zipf(burst_alpha) among them). Burst keys never appear outside their window."""
    rng = rng_for("W6", seed)
    perm = rng.permutation(universe)
    keys = key_names("k", perm[zipf_ranks(rng, universe, alpha, n)])
    for b in range(bursts):
        s = first + b * gap
        e = min(s + length, n)
        if s >= n:
            break
        hit = np.flatnonzero(rng.random(e - s) < share) + s
        ranks = zipf_ranks(rng, burst_keys, burst_alpha, len(hit))
        for pos, r in zip(hit.tolist(), ranks.tolist()):
            keys[pos] = f"v{b}_{r}"
    return uniform_lines(keys)
