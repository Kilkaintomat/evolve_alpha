from __future__ import annotations

import numpy as np
import pandas as pd

from helper import EMA, RANK, ZSCORE, TS_MEAN, SHIFT, LOG, SIGN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Extract base price fields
    close = panel["close"].unstack("secid")
    adj_close = panel["adj_close"].unstack("secid")
    open_p = panel["open"].unstack("secid")
    high = panel["high"].unstack("secid")
    low = panel["low"].unstack("secid")
    turnover = panel["turnover"].unstack("secid")
    
    # 2. Adjust high/low prices to prevent split distortions
    adj_factor = adj_close / close.replace(0, np.nan)
    adj_high = high * adj_factor
    adj_low = low * adj_factor
    
    # 3. Calculate stable long-term trend (90-day window)
    trend_anchor = TS_MEAN(adj_close, 90)
    trend_gap = (adj_close / trend_anchor.replace(0, np.nan)) - 1.0
    
    # 4. Parkinson-like range volatility estimation over 30 days
    hl_ratio = adj_high / adj_low.replace(0, np.nan)
    log_range = LOG(hl_ratio.where(hl_ratio > 0))
    vol_proxy = TS_MEAN(log_range, 30)
    
    # 5. Volatility-dampened trend
    damped_trend = trend_gap / vol_proxy.where(vol_proxy > 0.001)
    
    # 6. Decompose and Z-score overnight vs intraday sentiment
    prev_adj_close = SHIFT(adj_close, 1)
    overnight_return = LOG(open_p * adj_factor) - LOG(prev_adj_close.replace(0, np.nan))
    intraday_return = LOG(adj_close) - LOG(open_p * adj_factor.replace(0, np.nan))
    
    # Cross-sectional scaling to balance the variances of both return legs
    z_overnight = ZSCORE(overnight_return)
    z_intraday = ZSCORE(intraday_return)
    gap_sentiment = z_overnight - z_intraday
    
    # 7. Attention/Turnover Surge conditioning (from Parent 2)
    # Compute 10-day volume activity relative to its 63-day benchmark
    turnover_surge = TS_MEAN(turnover, 10) / TS_MEAN(turnover, 63).replace(0, np.nan)
    trend_sign = SIGN(damped_trend)
    conditioned_surge = turnover_surge * trend_sign
    
    # 8. Synthesize trend, sentiment, and volume dynamics
    # We reward volume-supported trends with strong overnight sentiment backings
    raw_combined = ZSCORE(damped_trend) + 0.3 * ZSCORE(conditioned_surge) - 0.2 * ZSCORE(gap_sentiment)
    
    # 9. Smooth with a 25-day EMA to suppress transaction costs and retain long-term alpha
    smoothed_signal = EMA(raw_combined, 25)
    
    # 10. Return final cross-sectional rankings
    return RANK(smoothed_signal)