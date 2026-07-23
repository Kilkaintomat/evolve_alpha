from __future__ import annotations

import numpy as np
import pandas as pd

from helper import EMA, RANK, TS_MEAN, TS_STD, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Extract necessary price fields from the panel
    px = panel["adj_close"].unstack("secid")
    open_p = panel["open"].unstack("secid")
    hi = panel["high"].unstack("secid")
    lo = panel["low"].unstack("secid")
    
    # 2. Compute a highly stable 90-day base trend anchor and its gap
    # Long base windows capture institutional consensus rather than retail noise
    trend_anchor = TS_MEAN(px, 90)
    gap = (px / trend_anchor) - 1.0
    
    # 3. Calculate a robust 30-day high-low Parkinson-like volatility proxy
    # This penalizes highly volatile speculative regimes
    hl_ratio = hi / lo.where(lo > 0)
    log_range = np.log(hl_ratio.where(hl_ratio > 0))
    vol_proxy = TS_MEAN(log_range, 30)
    
    # 4. Integrate overnight gap return scaled by volatility
    # Captures overnight news flow relative to the asset's typical trading range
    prev_close = SHIFT(px, 1)
    overnight_gap = (open_p - prev_close) / prev_close.where(prev_close > 0)
    overnight_signal = overnight_gap / vol_proxy.where(vol_proxy > 0.001)
    
    # 5. Resolve scaling bias using rank-based interaction instead of raw division
    # Subtracting volatility rank from the trend gap rank prioritizes stable price appreciation
    trend_strength = RANK(gap) - RANK(vol_proxy)
    
    # 6. Combine the trend strength and the overnight liquidity signal
    # Both signals are scale-free and present orthogonal information sources
    combined_raw = RANK(trend_strength) + RANK(overnight_signal)
    
    # 7. Apply a 30-day EMA filter on the raw signal to dramatically lower turnover
    # Smoothing BEFORE ranking preserves crucial time-series momentum characteristics
    smoothed_raw = EMA(combined_raw, 30)
    
    # 8. Return final cross-sectional rankings
    # The resulting book selects the top 5% of names with low volatility, strong trends, and positive overnight support
    return RANK(smoothed_raw)