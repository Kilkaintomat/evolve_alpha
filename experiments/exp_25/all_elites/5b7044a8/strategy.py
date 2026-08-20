from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, REGBETA, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core inputs
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['turnover'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Price-Volume interplay: VWAP-like price pressure
    # Deviation of close from high-low midpoint scaled by turnover
    mid = (h + l) / 2.0
    pressure = (c - mid) / (h - l + 1e-9)
    vol_weighted_signal = pressure * v

    # 2. Beta Neutrality Tilt: Reduce reliance on market-correlated noise
    # Estimate beta over 250 bars. We use the absolute deviation from 1.0 
    # to penalize stocks that are highly sensitive to market movements.
    beta = REGBETA(ret, mkt, 250)
    beta_neutral_bias = 1.0 - np.abs(beta)

    # 3. Combine and smooth: 
    # Multiply raw signal by beta bias to dampen high-beta stocks.
    # Apply ZSCORE for cross-sectional alignment.
    signal = ZSCORE(vol_weighted_signal * beta_neutral_bias)

    # 4. Smoothing: 
    # Use EMA with a half-life of 5 bars to reduce turnover and daily jitter.
    # This stabilizes the ranking over time.
    smoothed_signal = EMA(signal, 5)

    return smoothed_signal