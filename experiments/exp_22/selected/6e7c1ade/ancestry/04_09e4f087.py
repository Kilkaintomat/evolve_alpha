from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, ZSCORE, TS_MAX, TS_RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data for cross-sectional processing
    # Using adjusted/raw prices for microstructure capture
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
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
    # Volatility range captures liquidity stress, here we use abnormal volume as a filter
    liq_spread = (np.log(h / l + 1e-6) ** 2)
    abnormal_vol = TS_RANK(v, 20)

    # Combine into a composite signal conditioned by volume
    # Volume rank acts as a multiplier to prioritize high-conviction liquidity episodes
    raw_signal = (RANK(-vwap_dev) + RANK(gap) + RANK(dist_high) - RANK(liq_spread)) * abnormal_vol

    # 5. Smoothing: EMA(5) to balance signal decay and turnover
    # Shortened window to 5 to improve responsiveness to residual price changes
    smoothed = EMA(raw_signal, 5)

    # Final normalization into a cross-sectional ZSCORE
    # Ensures the factor is ready for ranking in the long-only engine
    return ZSCORE(smoothed)