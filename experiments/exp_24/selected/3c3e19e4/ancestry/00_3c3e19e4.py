from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_CORR, EMA, TS_STD, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Abnormal volume: volume relative to its 60-day average
    # Captures liquidity spikes that often signal institutional participation or exhaustion
    avg_vol = TS_MEAN(v, 60)
    abnormal_vol = v / (avg_vol + 1e-9)
    
    # 2. Price-Volume interplay: Correlation between returns and volume over 60 days
    # A persistent correlation between price and volume indicates flow-driven trends
    pv_corr = TS_CORR(RANK(ret), RANK(v), 60)
    
    # 3. Volatility normalization: adjust signals by their own trailing volatility
    # Normalizing by 20-day standard deviation acts as a risk-parity guard on signal weight
    vol_norm = TS_STD(ret, 20) + 1e-9
    
    # Combine microstructure signals
    # Abnormal volume provides the pressure, PV correlation indicates direction
    # We divide by vol_norm to dampen signals during high-volatility, low-quality regimes
    raw_signal = (RANK(abnormal_vol) * pv_corr) / vol_norm
    
    # 4. Smoothing: EMA(30) to reduce turnover and align with 252-day recency requirements
    # This stabilizes the rank order and reduces the turnover regularizer penalty
    smoothed_signal = EMA(raw_signal, 30)
    
    # Return the cross-sectional rank for market-neutral, long-only books
    return RANK(smoothed_signal)