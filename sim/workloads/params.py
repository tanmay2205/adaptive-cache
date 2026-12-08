"""Frozen generator parameters for W1-W9 (protocol Section 5.1, decision D-048).

Changing any value after a policy has run on the workload is a DEVIATION
(protocol Section 17). Every value marked ASSUMPTION has no external source.
"""
SEED = 0                    # ASSUMPTION: one seed for every synthetic workload
N_REQUESTS = 2_000_000      # ASSUMPTION: length of every synthetic workload
UNIVERSE = 1_000_000        # ASSUMPTION: number of distinct keys available

W1_ALPHAS = (0.6, 0.8, 1.0, 1.2)          # protocol Section 5.1 (four instances)

# W3 loop: background one-time keys make up 10% of requests, and the loop is
# 10% larger than the cache at the 10%-of-footprint size:
#   L = 1.1 * 0.10 * (L + B)  with B = 200,000  ->  L = 24,719.1, rounded up.
W3_BACKGROUND_FRACTION = 0.10             # ASSUMPTION
W3_LOOP_KEYS = 24_720                     # derived, see above

W4_HOT_KEYS = 20_000                      # ASSUMPTION: hot set, uniform popularity
W4_HOT_RUN = 80_000                       # ASSUMPTION: hot requests per cycle
W4_SCAN_RUN = 20_000                      # ASSUMPTION: one-time scan keys per cycle

W5_ALPHA = 1.0                            # ASSUMPTION
W5_PHASE = 200_000                        # ASSUMPTION: popularity reshuffled every phase

W6_ALPHA = 0.8                            # ASSUMPTION: background popularity
W6_BURSTS = 10                            # ASSUMPTION
W6_FIRST_BURST = 100_000                  # ASSUMPTION: start of burst 0
W6_BURST_GAP = 200_000                    # ASSUMPTION: distance between burst starts
W6_BURST_LEN = 40_000                     # ASSUMPTION: requests per burst window
W6_BURST_KEYS = 1_000                     # ASSUMPTION: fresh keys per burst
W6_BURST_SHARE = 0.5                      # ASSUMPTION: share of requests to the burst
W6_BURST_ALPHA = 1.0                      # ASSUMPTION: popularity inside a burst

W7_PRODUCTS = 100_000                     # ASSUMPTION: 3 keys per product
W7_PRODUCT_ALPHA = 0.8                    # ASSUMPTION
W7_ACTIVE_SESSIONS = 1_000                # ASSUMPTION: sessions interleaved at once
W7_P1_REVIEWS = 0.6                       # ASSUMPTION: P(reviews | product view)
W7_P2_RECS = 0.5                          # ASSUMPTION: P(recs | reviews)
W7_P_END = 0.2                            # ASSUMPTION: P(session ends after a chain)
W7_NOISE = 0.1                            # ASSUMPTION: P(random key instead of next step)

W8_ALPHA = 0.8                            # ASSUMPTION
W8_SIZE_MEDIAN = 4096                     # ASSUMPTION: log-normal median, bytes
W8_SIZE_SIGMA = 1.5                       # ASSUMPTION: log-normal sigma
W8_SIZE_MIN = 64                          # ASSUMPTION: clip
W8_SIZE_MAX = 1_048_576                   # ASSUMPTION: clip (1 MiB)
W8_COST_CLASSES = ((1.0, 0.6), (10.0, 0.3), (100.0, 0.1))  # ASSUMPTION: (ms, share)
