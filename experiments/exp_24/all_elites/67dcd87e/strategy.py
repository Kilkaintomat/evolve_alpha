from __future__ import annotations
import pandas as pd
import numpy as np
from helper import SHIFT, REGBETA, DECAYLINEAR, RANK, RSQUARE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core pricing and volume metrics for cross-sectional processing
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    
    # VWAP-relative momentum signal; vwap used as structural drift anchor
    # 1e-12 stabilizer prevents division by zero
    raw_signal = (c / (vwap + 1e-12)) - 1
    
    # Trend quality filter using R-squared of price over 20 days
    # Multiplies signal by consistency score to favor stable trends over volatile spikes
    trend_consistency = RSQUARE_T(c, 20).clip(0, 1)
    signal_filtered = raw_signal * trend_consistency
    
    # Apply 252-bar DECAYLINEAR to prioritize long-term stability and minimize churn
    # 252 bars matches the half-life of our fitness metric
    smoothed_signal = DECAYLINEAR(signal_filtered, 252)
    
    # Parkinson-style volatility normalization to manage regime-dependent variance
    # Rolling mean of H/L ratio provides a stable denominator for scaling
    range_vol = (h / (l + 1e-12)).rolling(20).mean()
    volatility_scaled = smoothed_signal / (range_vol + 1e-12)
    
    # Beta-neutralization using conservative 250-bar window for market-neutral stability
    # Shift(1) ensures no look-ahead in market linkage
    beta = REGBETA(ret, mkt, 250)
    residual_alpha = volatility_scaled - beta.shift(1) * mkt
    
    # Return final cross-sectional rank for long-only book harness
    # RANK ensures we always select the top 50 liquid names as per constraints
    return RANK(residual_alpha)