from __future__ import annotations
import pandas as pd
from helper import RANK, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking input data for cross-sectional operations
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # Shorter beta window (20 bars) to capture regime-specific idiosyncratic movements
    # as suggested by lineage and insights for faster sensitivity.
    beta = REGBETA(ret, mkt_ret, 20)
    residual_ret = ret - beta.shift(1) * mkt_ret
    
    # Use volume-weighted liquidity proxy to dampen noisy signals;
    # Median volume over 60 bars stabilizes the denominator.
    vol_median = vol.rolling(60).median()
    
    # Capture intraday price efficiency: distance between high and low range
    # scaled by idiosyncratic return performance.
    price_range = (high - low) / (close + 1e-9)
    raw_signal = (residual_ret / (price_range + 1e-9)) / (vol_median + 1e-9)
    
    # Increase smoothing to 90 bars to reduce signal turnover as suggested by 
    # turnover_reduction insight; this stabilizes the cross-sectional rank.
    smoothed_signal = DECAYLINEAR(raw_signal, 90)
    
    # Return RANK instead of ZSCORE to avoid outlier-driven noise as per
    # normalization_strategy insight; this keeps the ranking bounded.
    return RANK(smoothed_signal)