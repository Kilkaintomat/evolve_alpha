from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, TS_MAX, TS_MIN, TS_STD, RANK, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and volume data
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # Normalize price within 30-day range for mean-reversion
    hl_range = TS_MAX(h, 30) - TS_MIN(lo, 30)
    oscillator = (c - TS_MIN(lo, 30)) / (hl_range + 1e-8)

    # Add overnight gap sensitivity: (Close - Open) / Open captures microstructure noise
    gap = (c - o) / (o + 1e-8)
    
    # Use RANK of volume ratio for liquidity normalization to mitigate outlier impact
    v_ratio = RANK(v / v.rolling(20, min_periods=10).mean())
    
    # Combine oscillator, gap, and liquidity weight
    signal = (oscillator + gap) * v_ratio

    # Scale by volatility to penalize high-drawdown regimes and improve stability
    vol = TS_STD(ret, 20)
    scaled_signal = signal / (vol + 1e-8)

    # Apply EMA for signal smoothing to control turnover
    return EMA(scaled_signal, 10)