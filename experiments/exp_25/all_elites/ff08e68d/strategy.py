from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, ZSCORE, TS_RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data to wide format; use adj_close for returns and vwap for microstructure
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    tv = panel['turnover'].unstack('secid')

    # 1. Microstructure Pressure: capture deviation from VWAP
    # Normalize by price to get percentage-based deviation
    pressure = (c - vwap) / (c + 1e-9)

    # 2. Intraday Conviction Gate: normalize by daily range
    # High range volatility indicates noise; low range indicates conviction
    range_val = (h - l + 1e-9)
    vol_norm_pressure = pressure / range_val

    # 3. Liquidity Exhaustion Mechanism
    # Multiply by turnover to filter for high-conviction liquidity events
    # TS_RANK helps normalize across different volatility regimes
    liquidity_gate = TS_RANK(tv, 20)
    raw_signal = vol_norm_pressure * liquidity_gate

    # 4. Temporal Smoothing
    # Reduced decay window to 12 to increase sensitivity to recent microstructure
    # This balances noise reduction with the need to capture fast-moving alpha
    smoothed = DECAYLINEAR(raw_signal, 12)

    # 5. Final Cross-Sectional Ranking
    # ZSCORE keeps the distribution stable for rank-based selection
    return ZSCORE(smoothed)