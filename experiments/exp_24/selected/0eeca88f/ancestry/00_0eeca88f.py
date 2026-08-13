from __future__ import annotations
import pandas as pd
import numpy as np
from helper import SHIFT, REGBETA, DECAYLINEAR, RANK, RSQUARE_T, CORR, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core pricing, volume, and market data for cross-sectional processing
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Price-Volume interplay: identify trends supported by volume
    # Using 60-day window to capture sustainable buying interest
    pv_corr = CORR(c, v, 60)
    
    # 2. VWAP-relative momentum signal
    # Uses vwap as a proxy for fair value drift over time
    momentum = (c / (vwap + 1e-12)) - 1
    
    # 3. Trend Quality Filter: R-squared of price over 60 days
    # Dampens erratic signals; emphasizes consistent trends
    trend_consistency = RSQUARE_T(c, 60).clip(0, 1)
    
    # Combine momentum with volume support and trend consistency
    raw_signal = momentum * trend_consistency * pv_corr.clip(0, 1)

    # 4. Long-term smoothing to reduce signal churn
    # 252-bar DECAYLINEAR minimizes turnover while honoring the fitness half-life
    smoothed_signal = DECAYLINEAR(raw_signal, 252)
    
    # 5. Decay-weighted volatility normalization
    # Replace 20-day range scaling with a more persistent 126-day EMA intensity
    vol_scaler = EMA(ret.abs(), 126)
    vol_normalized = smoothed_signal / (vol_scaler + 1e-6)

    # 6. Beta-neutralization using 250-bar window
    # Ensure the alpha is idiosyncratic and not just market beta
    beta = REGBETA(ret, mkt, 250)
    residual_alpha = vol_normalized - beta.shift(1) * mkt
    
    # Cross-sectional ranking for long-only book harness
    return RANK(residual_alpha)