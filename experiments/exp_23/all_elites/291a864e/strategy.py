from __future__ import annotations
import pandas as pd
from helper import DECAYLINEAR, ZSCORE, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking raw data fields
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # Calculate relative intra-day price position and liquidity ratio
    range_val = (c - lo) / (h - lo + 1e-6)
    vol_ratio = v / v.rolling(20, min_periods=10).mean()
    
    # Capture overnight sentiment: open vs prior close jump
    # We use a 1-day lag to calculate the gap
    gap = (o - c.shift(1)) / c.shift(1)
    
    # Interaction: combined liquidity-weighted price pressure and overnight gap
    # The negative sign on the gap captures potential mean-reversion of overnight noise
    combined = (range_val * vol_ratio) - gap
    
    # Smooth the combined signal to improve persistence
    smoothed = DECAYLINEAR(combined, 60)
    
    # Residualize against the market to neutralise beta-exposure
    beta = REGBETA(ret, mkt, 250)
    factor = smoothed - (beta.shift(1) * mkt)
    
    # Return normalized rank-based signal to ensure cross-sectional stability
    return ZSCORE(factor)