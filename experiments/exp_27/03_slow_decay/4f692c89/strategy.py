from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and volume data from panel
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Microstructure: VWAP-Price divergence
    # Captures institutional trade execution pressure
    vwap_div = (c - vwap) / vwap

    # 2. Intraday vs Overnight: Gap behavior normalized by daily range
    # Measures overnight risk-taking vs daytime exhaustion
    daily_range = (h - l).replace(0, 1e-9)
    overnight_gap = (o / c.shift(1) - 1) / daily_range

    # 3. Liquidity weighting: Volume relative to moving average
    # Filters signals by institutional participation depth
    v_ma = v.rolling(20).mean()
    vol_weight = v / (v_ma + 1e-9)

    # 4. Composite signal generation
    # Combine microstructure and gap risk, gated by volume strength
    raw_signal = (vwap_div + overnight_gap) * vol_weight

    # 5. Temporal Smoothing: 30-day EMA to reduce churn
    # balances responsiveness to trend with turnover regularizer pressure
    smoothed = EMA(raw_signal, 30)

    # 6. Final cross-sectional normalization
    # ZSCORE/RANK ensures stable input for the beta-neutral projection
    return ZSCORE(RANK(smoothed))