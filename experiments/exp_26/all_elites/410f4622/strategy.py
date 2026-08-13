from __future__ import annotations
import pandas as pd
import numpy as np
from helper import TS_RANK, DECAYLINEAR, TS_CORR, TS_MEAN, EMA, ZSCORE, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data into frames for vectorized cross-sectional calculations
    o = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    lo = panel['low'].unstack('secid')
    hi = panel['high'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # 1. Microstructure Alpha: Volatility-normalized intraday price pressure
    # Using (low + open) - 2 * vwap to capture mean-reversion tendencies relative to daily average
    # Dividing by (high - low) + 1e-9 provides an ATR-like normalization to control for volatility
    intraday_p = ((lo + o) - (2 * vw)) / (hi - lo + 1e-9)
    
    # 2. Volume-conditioned conviction signal
    # Using 20-day correlation between returns and value turnover to identify liquidity-driven trends
    ret = c / c.shift(1) - 1.0
    conviction = TS_CORR(ret, val, 20)
    
    # 3. Smoothing for persistence
    # Applying DECAYLINEAR and EMA ensures the signals are stable over time, reducing turnover
    # and avoiding the high-churn pitfalls of the original binary signal
    s1 = DECAYLINEAR(RANK(intraday_p), 20)
    s2 = DECAYLINEAR(RANK(conviction), 20)
    
    # 4. Final Alpha Construction
    # Combining the two mechanisms into a unified score using ZSCORE for cross-sectional ranking
    # This maintains the sensitivity of the signal while ensuring rank-based stability
    combined = EMA(s1 + s2, 20)
    
    return ZSCORE(combined)