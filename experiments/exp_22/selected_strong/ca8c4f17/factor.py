from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, IMAX, EMA, ZSCORE, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    h = panel['high'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    val = panel['value'].unstack('secid').replace(0, 1e-6)
    ret = panel['ret'].unstack('secid')

    # 1. Slow Trend: 60-day IMAX captures longer term structural price direction
    # Using IMAX/60 normalizes the signal to a [0, 1] range for stability
    trend = IMAX(h, 60) / 60.0

    # 2. Fast Mean Reversion: 5-day return reversal component
    # Reversal signals effectively complement momentum-based indicators
    reversal = -1.0 * (c / SHIFT(c, 5) - 1.0)

    # 3. Liquidity/Volume Interplay: Rank-based volume-weighted price impact proxy
    # Replaces the noisy raw Amihud ratio with a stable rank-based interaction
    vol_impact = RANK(val) * RANK(ret.abs())
    
    # 4. Construct composite signal using ZSCORE for variance-adjusted weighting
    # This allows the model to capture relative strength differences between assets
    # Weights are chosen to balance trend, reversal, and liquidity impact
    raw_signal = (ZSCORE(trend) * 0.5) + (ZSCORE(reversal) * 0.3) - (ZSCORE(vol_impact) * 0.2)

    # 5. Temporal Smoothing: Reduced EMA window to 12 bars to increase responsiveness
    # A 12-day window balances turnover regularizer costs with the need for low latency
    return EMA(raw_signal, 12)