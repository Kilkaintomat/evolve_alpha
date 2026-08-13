from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, TS_STD, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives for per-security processing
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid') # Normalized volume measure
    ret = close.pct_change()
    
    # 1. Microstructure: Intraday VWAP pressure (liquidity signal)
    vwap_pressure = (close / vwap) - 1
    
    # 2. Volume-weighted price trend using turnover ratio to normalize stock scale
    vol_ma = turnover.rolling(20).mean()
    price_trend = ret * vol_ma
    
    # 3. Short-term microstructure reversal component (5-day)
    # Introduces mean-reversion to counter sluggish long-term trends
    reversal = -DELTA(ret, 5)
    
    # 4. Volatility scaling: normalize to prevent high-vol junk dominating the rank
    # 60-day window captures stable regime-adjusted volatility
    vol_norm = TS_STD(close, 60) + 1e-9
    raw_signal = (vwap_pressure + price_trend + reversal * 0.5) / vol_norm
    
    # 5. Temporal smoothing: DECAYLINEAR (90 bars) significantly reduces turnover
    # to align with target rank autocorrelation and persistence constraints
    smoothed = DECAYLINEAR(raw_signal, 90)
    
    # 6. Cross-sectional stabilization: ZSCORE ensures a standard normal distribution
    # required for the beta-neutral projection mechanism
    return ZSCORE(smoothed)