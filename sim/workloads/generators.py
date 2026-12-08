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
