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


# ---------------------------------------------------------------- W7 to W9

def _w7_key(kid: int) -> str:
    x, t = divmod(kid, 3)
    return (f"p{x}", f"p{x}_rev", f"p{x}_rec")[t]


def w7_sequence(seed: int = P.SEED, n: int = P.N_REQUESTS,
                products: int = P.W7_PRODUCTS, alpha: float = P.W7_PRODUCT_ALPHA,
                active: int = P.W7_ACTIVE_SESSIONS, p1: float = P.W7_P1_REVIEWS,
                p2: float = P.W7_P2_RECS, p_end: float = P.W7_P_END,
                noise: float = P.W7_NOISE) -> tuple[list[int], list[int]]:
    """Return (session numbers, key ids) for W7. Key id = 3*product + type,
    type 0 = product page, 1 = reviews, 2 = recommendations."""
    rng = rng_for("W7", seed)
    perm = rng.permutation(products)
    prod_pool = perm[zipf_ranks(rng, products, alpha, n)].tolist()
    slot = rng.integers(0, active, size=n).tolist()
    is_noise = (rng.random(n) < noise).tolist()
    noise_key = rng.integers(0, 3 * products, size=n).tolist()
    u_step = rng.random(n).tolist()
    u_end = rng.random(n).tolist()
    sess_of = list(range(active))          # session number held by each slot
    state = [0] * active                   # 0 product, 1 reviews, 2 recs
    prod = [0] * active
    next_sess, ptr = active, 0
    sessions, kids = [], []
    for i in range(n):
        s = slot[i]
        sessions.append(sess_of[s])
        if is_noise[i]:
            kids.append(noise_key[i])
            continue
        st = state[s]
        if st == 0:
            prod[s] = prod_pool[ptr]
            ptr += 1
            kids.append(3 * prod[s])
            go_on = u_step[i] < p1
        elif st == 1:
            kids.append(3 * prod[s] + 1)
            go_on = u_step[i] < p2
        else:
            kids.append(3 * prod[s] + 2)
            go_on = False
        if go_on:
            state[s] = st + 1
        else:
            state[s] = 0
            if u_end[i] < p_end:
                sess_of[s] = next_sess
                next_sess += 1
    return sessions, kids


def gen_w7(seed: int = P.SEED, n: int = P.N_REQUESTS, **kw) -> Iterator[str]:
    sessions, kids = w7_sequence(seed=seed, n=n, **kw)
    return uniform_lines([_w7_key(k) for k in kids], [f"u{s}" for s in sessions])


def object_sizes_costs(rng: np.random.Generator, n_objects: int) -> tuple[list[int], list[float]]:
    """Per-object size (log-normal, clipped) and miss cost (class draw), in id order.
    Size and cost are drawn independently of each other and of popularity."""
    raw = rng.lognormal(mean=np.log(P.W8_SIZE_MEDIAN), sigma=P.W8_SIZE_SIGMA, size=n_objects)
    sizes = np.clip(np.rint(raw), P.W8_SIZE_MIN, P.W8_SIZE_MAX).astype(np.int64)
    values = [c for c, _ in P.W8_COST_CLASSES]
    shares = [s for _, s in P.W8_COST_CLASSES]
    costs = rng.choice(values, size=n_objects, p=shares)
    return sizes.tolist(), costs.tolist()


def _sized_lines(keys, kids, sizes, costs, sessions=None) -> Iterator[str]:
    for i, (k, kid) in enumerate(zip(keys, kids)):
        s = "-" if sessions is None else sessions[i]
        yield f"{i},{s},{k},GET,{sizes[kid]},{costs[kid]:.3f}\n"


def gen_w8(seed: int = P.SEED, n: int = P.N_REQUESTS, universe: int = P.UNIVERSE,
           alpha: float = P.W8_ALPHA) -> Iterator[str]:
    """W8 Zipf(alpha) with per-object log-normal size and class-based miss cost."""
    rng = rng_for("W8", seed)
    perm = rng.permutation(universe)
    kids = perm[zipf_ranks(rng, universe, alpha, n)].tolist()
    sizes, costs = object_sizes_costs(rng_for("W8", seed, 1), universe)
    return _sized_lines((f"k{k}" for k in kids), kids, sizes, costs)


def gen_w9(seed: int = P.SEED, n: int = P.N_REQUESTS,
           products: int = P.W7_PRODUCTS, **kw) -> Iterator[str]:
    """W9 = the W7 request sequence (same seed) with W8-style sizes and costs."""
    sessions, kids = w7_sequence(seed=seed, n=n, products=products, **kw)
    sizes, costs = object_sizes_costs(rng_for("W9", seed, 1), 3 * products)
    return _sized_lines([_w7_key(k) for k in kids], kids, sizes, costs,
                        [f"u{s}" for s in sessions])


def catalogue(seed: int = P.SEED) -> dict:
    """Name -> zero-argument callable producing the full-size workload."""
    cat = {f"W1_zipf_a{a}": (lambda a=a: gen_w1(a, seed)) for a in P.W1_ALPHAS}
    cat.update({
        "W2_uniform": lambda: gen_w2(seed), "W3_loop": lambda: gen_w3(seed),
        "W4_scan": lambda: gen_w4(seed), "W5_shift": lambda: gen_w5(seed),
        "W6_burst": lambda: gen_w6(seed), "W7_session": lambda: gen_w7(seed),
        "W8_sizecost": lambda: gen_w8(seed), "W9_session_sizecost": lambda: gen_w9(seed),
    })
    return cat
