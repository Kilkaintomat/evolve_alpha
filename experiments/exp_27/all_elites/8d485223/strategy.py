from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives to wide format for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    
    # 1. Overnight Gap: Capture sentiment shift from previous close to current open
    gap = (open_p / close.shift(1) - 1)
    
    # 2. Intraday Trend: Measure buying pressure relative to traded range
    # Parkinson range proxy for volatility-adjusted trend momentum
    intraday_trend = (close - open_p) / (high - low + 1e-9)
    
    # 3. Volume-Weighted Price Pressure: Interaction of flow and trend
    # Median volume filter reduces sensitivity to outlier spikes
    vol_med60 = volume.rolling(60).median()
    flow = (volume / (vol_med60 + 1e-9)) * intraday_trend
    
    # 4. Composite Signal: Combine cross-sectional drivers
    # Combining gap and flow allows for both overnight and intraday alpha capture
    raw_signal = gap + flow
    
    # 5. Volatility Normalization: Parkinson range volatility estimate
    # Normalize by range to prevent high-volatility names from dominating the rank
    log_range_sq = (np.log(high / (low + 1e-9))**2) / (4 * np.log(2))
    vol_adj = log_range_sq.rolling(60).median().pow(0.5) + 1e-9
    
    # 6. Smoothing: EMA(60) reduces churn and stabilizes signal turnover
    # Consistent with turnover optimization goals to reduce the regularizer penalty
    smoothed = EMA(raw_signal / vol_adj, span=60)
    
    # 7. Final Cross-Sectional Ranking: Rank ensures stationary signal distribution
    # Suitable for beta-neutral projection and long/short book construction
    return ZSCORE(RANK(smoothed))