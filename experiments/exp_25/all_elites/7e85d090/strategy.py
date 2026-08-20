from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, RANK, EMA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core data
    close = panel['close'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Abnormal Volume: Using 60-bar EMA to capture institutional flow
    # EMA is preferred for its recursive, low-memory computational structure
    vol_ema = EMA(volume, 60)
    abnormal_vol = volume / (vol_ema + 1e-9)

    # 2. Price Pressure: 20-day mean-reversion of returns
    # Captured as negative deviation from the rolling mean, signaling exhaustion
    pressure = -1.0 * (ret - EMA(ret, 20))

    # 3. Non-linear Interaction: Volume-Weighted Pressure
    # Instead of simple addition, we weigh pressure by abnormal volume to focus on liquidity spikes
    # This interaction effectively targets high-conviction exhaustion events
    raw_signal = pressure * ZSCORE(abnormal_vol)

    # 4. Persistence Optimization: 40-bar EMA smoothing
    # A shorter window relative to previous iterations balances turnover with signal decay
    # EMA smoothing reduces high-frequency volatility in the rank series
    smoothed_alpha = EMA(raw_signal, 40)

    # 5. Final Ranking for the cross-section
    # Cross-sectional ranking ensures the factor is neutral to market levels
    return RANK(smoothed_alpha)