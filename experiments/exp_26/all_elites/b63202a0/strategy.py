from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, ZSCORE, DECAYLINEAR, TS_MEAN, TS_STD, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector operations
    close = panel['close'].unstack('secid')
    open_px = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    
    # 1. Volume-Weighted Overnight Gap: captures institutional conviction
    # Using 60-day mean for more stable volume normalization
    vol_mean = TS_MEAN(volume, 60)
    gap = LOG(open_px / close.shift(1).replace(0, np.nan))
    gap_conviction = gap * (volume / (vol_mean + 1e-6))
    # DECAYLINEAR(20) balances responsiveness and stability
    gap_signal = DECAYLINEAR(gap_conviction, 20)
    
    # 2. Volatility-Adjusted Intraday Price Pressure
    # Normalizing by 60d volatility to capture relative mean-reversion strength
    pressure = (close / vwap) - 1.0
    vol_norm_pressure = pressure / (TS_STD(pressure, 60) + 1e-9)
    
    # 3. Composite construction using rank-based normalization
    # Scaling via RANK and DECAYLINEAR ensures cross-sectional robustness
    alpha = RANK(gap_signal) - RANK(vol_norm_pressure)
    
    # 4. Final smoothing and ZSCORE to ensure stability in the cross-section
    # Smoothing with 20-day decay to manage signal turnover effectively
    final_signal = DECAYLINEAR(alpha, 20)
    return ZSCORE(final_signal)