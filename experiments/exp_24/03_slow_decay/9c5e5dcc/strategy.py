from __future__ import annotations
import pandas as pd
import numpy as np
from helper import SHIFT, REGBETA, DECAYLINEAR, RANK, RSQUARE_T, CORR, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core pricing, volume, and market data for cross-sectional processing
    # Using unstack to convert to (begin x secid) structure
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Price-Volume interplay: identify trends supported by volume
    # Using 60-day window to capture sustainable buying interest
    pv_corr = CORR(c, v, 60).clip(0, 1) # Filter by volume-price co-movement
    
    # 2. VWAP-relative momentum signal
    # Uses vwap as a proxy for fair value drift over time
    momentum = (c / (vwap + 1e-12)) - 1
    
    # 3. Trend Quality Filter: R-squared of price over 60 days
    # Dampens erratic signals; emphasizes consistent trends
    trend_consistency = RSQUARE_T(c, 60).clip(0, 1)
    
    # Combine momentum with volume support and trend consistency
    raw_signal = momentum * trend_consistency * pv_corr

    # 4. Parkinson range volatility normalization for robustness
    # Uses range (H/L) to measure intraday volatility more effectively than EMA
    parkinson_vol = (np.log(h / (l + 1e-9)) ** 2).rolling(20).mean()
    vol_normalized = raw_signal / (np.sqrt(parkinson_vol) + 1e-6)

    # 5. Smoothing to reduce signal churn
    # Lowered window to 60 to improve recency-weighted ICIR despite higher turnover
    smoothed_signal = DECAYLINEAR(vol_normalized, 60)
    
    # 6. Beta-neutralization using 250-bar window
    # Ensure the alpha is idiosyncratic and not just market beta
    beta = REGBETA(ret, mkt, 250)
    residual_alpha = smoothed_signal - beta.shift(1) * mkt
    
    # Cross-sectional ranking for long-only book harness
    return RANK(residual_alpha)