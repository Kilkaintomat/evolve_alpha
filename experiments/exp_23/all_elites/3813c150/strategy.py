from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, ZSCORE, REGBETA, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking raw data for cross-sectional operations
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    v = panel['volume'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # Calculate volume-weighted price pressure: divergence from daily VWAP
    # This captures short-term microstructure inefficiencies
    pressure = (c - vw) / (c + 1e-6)
    
    # Scale by liquidity: inverse of 20-day turnover ratio to avoid noisy, illiquid names
    # 1e-6 prevents division by zero
    turnover_20 = v.rolling(20, min_periods=10).mean()
    liquidity_adj = 1.0 / (turnover_20 + 1e-6)
    
    signal = pressure * liquidity_adj
    
    # Smooth the raw signal to increase information decay horizon
    smoothed = DECAYLINEAR(signal, 60)
    
    # Residualize against market returns using a 60-bar window for responsiveness
    # This isolates stock-specific idiosyncratic patterns
    beta = REGBETA(ret, mkt, 60)
    factor = smoothed - (beta.shift(1) * mkt)
    
    # Normalize cross-sectionally to ensure stability and reduce autocorrelation of raw values
    return ZSCORE(factor)