from __future__ import annotations
import pandas as pd
from helper import EMA, RSQUARE_T, SLOPE_T, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data to wide format; using 63-day window for stability consistent with survivor profiles.
    ret = panel['ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # Trend Quality Metric: Sign of slope * R^2 provides a robust measure of trend consistency.
    # This replaces the high-frequency/noisy volume RSI with a more durable signal.
    trend_quality = RSQUARE_T(ret, 63) * SLOPE_T(ret, 63)
    
    # Liquidity-weighted volume surge: volume relative to its 63-day EMA.
    # This acts as a filter to ensure trends are supported by abnormal volume flow.
    vol_ma = EMA(vol, 63)
    vol_surge = vol / (vol_ma + 1e-12)
    
    # Combining trend and volume into a single signal.
    # The multiplication ensures we only favor trends that exhibit strong volume conviction.
    raw_signal = trend_quality * vol_surge
    
    # Final smoothing: EMA(63) ensures the rank remains stable over time,
    # reducing signal turnover to align with the 10x annual turnover target.
    smoothed_signal = EMA(raw_signal, 63)
    
    # Final normalization using RANK to ensure consistent cross-sectional comparability.
    return RANK(smoothed_signal)