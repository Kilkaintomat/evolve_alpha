from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, ZSCORE, TS_RANK, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data to wide format; use adj_close for returns and vwap for microstructure
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    tv = panel['value'].unstack('secid') # Using 'value' (ruble turnover) as it better represents liquidity
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure Pressure: capture deviation from VWAP
    # Normalize by price to get percentage-based deviation
    pressure = (c - vwap) / (c + 1e-9)

    # 2. Intraday Conviction Gate: normalize by daily range
    # High range volatility indicates noise; low range indicates conviction
    range_val = (h - l + 1e-9)
    vol_norm_pressure = pressure / range_val

    # 3. Liquidity Exhaustion Mechanism
    # TS_RANK helps normalize across different volatility regimes, using 'value' for institutional footprint
    liquidity_gate = TS_RANK(tv, 60)
    raw_signal = vol_norm_pressure * liquidity_gate

    # 4. Regime Adjustment
    # Multiply by market trend to align with IMOEX direction
    mkt_trend = TS_MEAN(mkt_ret, 20)
    regime_bias = np.sign(mkt_trend)
    biased_signal = raw_signal * regime_bias

    # 5. Temporal Smoothing
    # Increased decay window to 80 to reduce turnover and focus on persistent microstructure signals
    smoothed = DECAYLINEAR(biased_signal, 80)

    # 6. Final Cross-Sectional Ranking
    # ZSCORE keeps the distribution stable for rank-based selection
    return ZSCORE(smoothed)