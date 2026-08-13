from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, ZSCORE, TS_MAX, TS_MIN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data efficiently for cross-sectional processing
    # Using adjusted/raw prices for microstructure capture
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    prev_c = c.shift(1)

    # 1. Microstructure: Mean reversion to VWAP
    # Deviation from vwap captures short-term over/underpricing
    vwap_dev = c / vwap - 1.0

    # 2. Overnight Gap: Intraday/Overnight decomposition
    # Gap captures structural inefficiency at the open relative to previous close
    gap = (o / prev_c) - 1.0

    # 3. Path Quality: Distance to rolling high
    # Captures trend strength independent of simple time-series rank
    dist_high = c / TS_MAX(h, 20) - 1.0

    # 4. Liquidity proxy: Parkinson-like spread measure
    # Volatility range captures liquidity stress independent of momentum
    liq_spread = (np.log(h / l) ** 2)

    # Combine into a composite signal
    # Use rank-based combination to ensure cross-sectional robustness
    # Signs chosen based on historical microstructure intuition (negative return to vwap)
    raw_signal = (RANK(-vwap_dev) + RANK(gap) + RANK(dist_high) - RANK(liq_spread))

    # 5. Smoothing: EMA(10) to balance signal decay and turnover
    # Prevents high-frequency noise from generating excessive trade signals
    smoothed = EMA(raw_signal, 10)

    # Final normalization into a cross-sectional ZSCORE
    # Ensures the factor is ready for ranking in the long-only engine
    return ZSCORE(smoothed)