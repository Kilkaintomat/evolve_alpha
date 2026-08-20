from __future__ import annotations
import pandas as pd
from helper import DECAYLINEAR, ZSCORE, REGBETA, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking raw data fields
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usd = panel['usdrub'].unstack('secid')

    # Calculate relative intra-day price position and liquidity ratio
    range_val = (c - lo) / (h - lo + 1e-6)
    vol_ratio = v / v.rolling(20, min_periods=10).mean()
    
    # Capture overnight sentiment: open vs prior close jump
    gap = (o - c.shift(1)) / c.shift(1)
    
    # Basic price pressure mechanism
    combined = (range_val * vol_ratio) - gap
    
    # Apply macro-regime interaction using 252-day USDRUB trend to modulate signal
    # Helps shift stance based on exogenous economic environment
    usd_trend = (usd - SHIFT(usd, 252)) / (SHIFT(usd, 252) + 1e-6)
    macro_conditioned = combined * usd_trend
    
    # Smooth the combined signal to improve persistence
    # Window set to 30 to reduce autocorrelation while maintaining low turnover
    smoothed = DECAYLINEAR(macro_conditioned, 30)
    
    # Residualize against the market to neutralise beta-exposure
    # Window reduced to 60 to capture time-varying beta sensitivities
    beta = REGBETA(ret, mkt, 60)
    factor = smoothed - (beta.shift(1) * mkt)
    
    # Return normalized rank-based signal to ensure cross-sectional stability
    return ZSCORE(factor)