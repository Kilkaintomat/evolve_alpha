from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, TS_MAX, TS_MIN, TS_STD, RANK, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and volume data with 21-day synchronization
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # Normalize price within 21-day range for mean-reversion
    win = 21
    hl_range = TS_MAX(h, win) - TS_MIN(lo, win)
    oscillator = (c - TS_MIN(lo, win)) / (hl_range + 1e-8)

    # Capture microstructure risk using log of Parkinson range (H/L)
    parkinson_vol = np.log((h / (lo + 1e-8))**2)
    
    # Use RANK of volume ratio for liquidity normalization to mitigate outlier impact
    v_ratio = RANK(v / v.rolling(win, min_periods=10).mean())
    
    # Combine oscillator and microstructure risk, weighted by liquidity
    # We use ZSCORE cross-sectionally to ensure neutrality
    raw_signal = (oscillator - parkinson_vol) * v_ratio
    
    # Scale by 21-day volatility to penalize high-drawdown regimes
    vol = TS_STD(ret, win)
    scaled_signal = ZSCORE(raw_signal) / (vol + 1e-8)

    # Apply EMA for faster signal decay (window 5) to control turnover better
    return EMA(scaled_signal, 5)