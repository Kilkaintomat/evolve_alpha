from __future__ import annotations
import pandas as pd
import numpy as np
from helper import REGBETA, EMA, ZSCORE, SLOPE_T, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking to wide format for cross-sectional operations.
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # 1. Idiosyncratic return (beta-neutral) using 90-bar lookback.
    # Captures firm-specific momentum while filtering out market exposure.
    beta = REGBETA(ret, mkt_ret, 90)
    resid_ret = ret - beta.shift(1) * mkt_ret
    
    # 2. Macro-conditioned tilt: Use ZSCORE of the 60-day USDRUB trend.
    # Provides a continuous signal intensity rather than a binary flip, smoothing transitions.
    usdrub_trend = (usdrub / usdrub.shift(60) - 1.0).fillna(0)
    macro_tilt = ZSCORE(usdrub_trend)
    
    # 3. Volume-weighted consistency: Scale returns by relative volume trend.
    # Ensures that momentum signals are prioritized only when supported by relative activity.
    vol_ma = EMA(vol, 90)
    vol_weight = vol / (vol_ma + 1e-12)
    
    # 4. Trend-to-volatility ratio as a path-quality filter.
    # Filters out erratic moves and identifies consistent performance trends.
    trend_conviction = SLOPE_T(resid_ret, 60) / (TS_STD(resid_ret, 60) + 1e-12)
    
    # 5. Combine components: Idiosyncratic return * volume support * trend quality * macro context.
    # This multiplicative structure isolates high-quality trends in supportive regimes.
    raw_signal = resid_ret * vol_weight * trend_conviction * macro_tilt
    
    # 6. Smooth with 90-bar EMA to improve recency-responsiveness.
    # 90 bars balances rank autocorrelation with the need to adapt to regime changes.
    smoothed_signal = EMA(raw_signal, 90)
    
    # 7. Final ZSCORE normalization for stable, rankable factor construction.
    return ZSCORE(smoothed_signal)