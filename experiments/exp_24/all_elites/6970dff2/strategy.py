from __future__ import annotations
import pandas as pd
import numpy as np
from helper import SHIFT, REGBETA, DECAYLINEAR, RANK, ZSCORE, RSQUARE_T, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for wide-format processing
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Structural Momentum: VWAP-relative price drift
    # Captured as the percentage distance of close from VWAP to measure structural drift
    raw_signal = (c / (vwap + 1e-12)) - 1
    
    # 2. Trend Quality Filtering: Incorporate trend consistency (R-squared)
    # Prioritizes stocks showing stable, less volatile trends to improve risk-adjusted metrics
    trend_consistency = RSQUARE_T(c, 20)
    signal_filtered = raw_signal * trend_consistency
    
    # 3. Smoothing for Stability: Extended window to 252 bars
    # DRASTICALLY reduce turnover by using a full-year decay window to filter high-frequency noise
    smoothed_signal = DECAYLINEAR(signal_filtered, 252)
    
    # 4. Volatility Normalization: Smoothed Parkinson (using EMA instead of rolling mean)
    # EMA volatility normalization provides smoother signal scaling and reduces jitter
    range_vol = EMA((h / (l + 1e-12))**2, 20)
    volatility_scaled = smoothed_signal / (range_vol + 1e-12)
    
    # 5. Market Neutralization: 250-bar lag-1 beta-residualization
    # Removes market exposure for a pure alpha signal
    beta = REGBETA(ret, mkt, 250)
    residual_alpha = volatility_scaled - beta.shift(1) * mkt
    
    # Final cross-sectional ranking
    return RANK(residual_alpha)