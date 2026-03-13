"""
compress.py — Agent-modifiable zstd compression parameters.

This is the only file you edit. Tune the parameters below to minimize
compression_ratio on the Silesia benchmark. Lower ratio = better compression.

Do NOT modify evaluate.py or the evaluate_compression_ratio function.

Run with:
    uv run compress.py > run.log 2>&1

Extract key metric:
    grep "^compression_ratio:" run.log
"""

import time
import zstandard as zstd
from evaluate import evaluate_compression_ratio, TIME_BUDGET

# ---- PARAMETERS (tune these) ----------------------------------------

COMPRESSION_LEVEL = 3       # 1–22: higher = better compression but slower
                             # NB: when set, it overrides the low-level params below

WINDOW_LOG = 23             # 10–27: dictionary window size is 2^n bytes
CHAIN_LOG = 16              # 6–28: affects match-finding depth (BTLAZY2/BTOPT/BTULTRA)
HASH_LOG = 19               # 6–26: controls hash table size
SEARCH_LOG = 3              # 1–9: number of search attempts per position
MIN_MATCH = 3               # 3–7: minimum match length in bytes
TARGET_LENGTH = 0           # 0+: match length that causes search to stop (0 = auto)

STRATEGY = zstd.STRATEGY_DFAST  # matching strategy — options from fastest to best:
# zstd.STRATEGY_FAST       — single hash, very fast
# zstd.STRATEGY_DFAST      — double hash, good default
# zstd.STRATEGY_GREEDY     — greedy parser
# zstd.STRATEGY_LAZY       — lazy parser (1-level look-ahead)
# zstd.STRATEGY_LAZY2      — lazy parser (2-level look-ahead)
# zstd.STRATEGY_BTLAZY2    — binary tree + lazy2
# zstd.STRATEGY_BTOPT      — binary tree + optimal parser
# zstd.STRATEGY_BTULTRA    — maximum compression
# zstd.STRATEGY_BTULTRA2   — ultra-maximum compression (very slow)

# ---- END PARAMETERS --------------------------------------------------


def compress(data: bytes) -> bytes:
    params = zstd.ZstdCompressionParameters(
        compression_level=COMPRESSION_LEVEL,
        window_log=WINDOW_LOG,
        chain_log=CHAIN_LOG,
        hash_log=HASH_LOG,
        search_log=SEARCH_LOG,
        min_match=MIN_MATCH,
        target_length=TARGET_LENGTH,
        strategy=STRATEGY,
    )
    compressor = zstd.ZstdCompressor(compression_params=params)
    return compressor.compress(data)


if __name__ == "__main__":
    t0 = time.time()
    ratio = evaluate_compression_ratio(compress)
    elapsed = time.time() - t0

    if elapsed > TIME_BUDGET:
        print(f"WARNING: run exceeded time budget ({elapsed:.1f}s > {TIME_BUDGET}s)")

    print("---")
    print(f"compression_ratio:   {ratio:.6f}")
    print(f"compression_seconds: {elapsed:.1f}")
    print(f"compression_level:   {COMPRESSION_LEVEL}")
    print(f"window_log:          {WINDOW_LOG}")
    print(f"chain_log:           {CHAIN_LOG}")
    print(f"hash_log:            {HASH_LOG}")
    print(f"search_log:          {SEARCH_LOG}")
    print(f"min_match:           {MIN_MATCH}")
    print(f"target_length:       {TARGET_LENGTH}")
    print(f"strategy:            {STRATEGY}")
