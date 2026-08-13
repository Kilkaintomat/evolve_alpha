from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, ZSCORE, TS_RANK, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    # Using adj_close for returns and vwap for microstructure divergence
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    tv = panel['turnover'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure Pressure: capture deviation from VWAP
    # Deviation normalized by price to get percentage-based signal
    pressure = (c - vwap) / (c + 1e-9)

    # 2. Intraday Conviction Gate: normalize by daily range
    # High range volatility indicates noise; low range indicates institutional conviction
    range_val = (h - l + 1e-9)
    vol_norm_pressure = pressure / range_val

    # 3. Liquidity Exhaustion Mechanism
    # Using TS_RANK to identify high-conviction liquidity events across history
    liquidity_gate = TS_RANK(tv, 20)
    raw_signal = vol_norm_pressure * liquidity_gate

    # 4. Market Regime Filter: Align signal with broader IMOEX trend
    # Using 20-day mean of market returns to define the current trend
    mkt_trend = TS_MEAN(mkt_ret, 20)
    regime_filter = np.sign(mkt_trend)

    # 5. Temporal Smoothing
    # Increased decay window to 60 to filter noise and reduce signal turnover significantly
    smoothed = DECAYLINEAR(raw_signal * regime_filter, 60)

    # 6. Final Cross-Sectional Ranking
    # ZSCORE keeps the distribution stable for rank-based selection
    return ZSCORE(smoothed)