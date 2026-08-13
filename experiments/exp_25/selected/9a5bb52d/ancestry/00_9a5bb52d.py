from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, TS_MEAN, EMA, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Corwin-Schultz spread proxy (range-based liquidity)
    # Using high/low ratios to measure microstructure friction
    log_high_low = np.log(high / low)
    spread = (log_high_low ** 2).rolling(20).mean()
    
    # 2. Macro-conditioned tilt: 60-day USDRUB trend interaction
    # This modulates signals based on FX environment to reduce style correlation
    usdrub_trend = (usdrub / SHIFT(usdrub, 60)) - 1.0
    
    # 3. Momentum component: 20-day price trend
    # Standard momentum baseline
    mom = (close / SHIFT(close, 20)) - 1.0
    
    # 4. Composite signal with macro tilt and liquidity penalty
    # Combining momentum and macro-trend while penalizing illiquidity (spread)
    raw_signal = (mom * usdrub_trend) / (spread + 1e-9)
    
    # 5. Smoothing: Using a long window EMA to reduce signal turnover
    # This directly targets the signal_turnover_ann penalty of the lineage
    smoothed_signal = EMA(raw_signal, 90)
    
    # 6. Final RANK for cross-sectional stability
    # Ensures an even distribution of weights across the 50-stock universe
    return RANK(smoothed_signal)