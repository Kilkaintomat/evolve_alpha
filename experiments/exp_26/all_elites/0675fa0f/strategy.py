from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, TS_CORR, TS_MEAN, ZSCORE, SHIFT, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data to wide format for cross-sectional operations
    o = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    lo = panel['low'].unstack('secid')
    hi = panel['high'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    c_lag = SHIFT(c, 1)

    # 1. Microstructure Alpha: Volatility-normalized intraday price pressure
    # Using (low + open) - 2 * vwap; normalized by (high - low) to control for volatility
    intraday_p = ((lo + o) - (2 * vw)) / (hi - lo + 1e-9)
    
    # 2. Volume-conditioned conviction signal
    # Using 20-day correlation between returns and value to capture liquidity flow persistence
    conviction = TS_CORR(ret, val, 20)
    
    # 3. Overnight Gap Component
    # Captures mean reversion or momentum of overnight news sentiment
    # Scaled by rolling 20-day standard deviation to account for volatility regimes
    gap = (o - c_lag) / (c_lag + 1e-9)
    gap_scaled = gap / (TS_STD(ret, 20) + 1e-9)
    
    # 4. Composite Alpha Generation
    # Combining components with weights favoring the microstructure alpha
    # We use a single DECAYLINEAR smoothing to balance turnover and responsiveness
    raw_signal = (0.5 * intraday_p) + (0.3 * conviction) + (0.2 * gap_scaled)
    
    # Applying DECAYLINEAR to ensure signal stability without redundant EMA lag
    # Window of 20 balances persistence and turnover reduction
    smoothed = DECAYLINEAR(raw_signal, 20)
    
    # 5. Final Normalization
    # Returning ZSCORE maintains the cross-sectional ranking structure
    return ZSCORE(smoothed)