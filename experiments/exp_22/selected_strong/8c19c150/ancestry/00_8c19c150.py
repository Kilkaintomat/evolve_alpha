from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-sectional processing
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    adj_c = panel['adj_close'].unstack('secid')

    # 1. Beta-Residual Return: Isolate idiosyncratic component (250-day window for stability)
    beta = REGBETA(ret, mkt_ret, 250)
    res_ret = ret - beta.shift(1) * mkt_ret
    
    # 2. Parkinson Volatility: Measure structural daily noise (log range)
    # Using log(H/L) is a robust estimator of daily price range/volatility
    parkinson = np.log((h / l).replace(0, 1e-6))
    
    # 3. Volatility-Adjusted Trend: Combine momentum with a range-based vol penalty
    # Using a 60-day EMA for trend and 20-day for vol to capture current regime noise
    trend = EMA(res_ret, 60)
    vol_smooth = EMA(parkinson, 20)
    
    # 4. Non-linear interaction: Divide trend by vol to favor strong-low-vol trends
    # This interaction scales momentum by the inverse of volatility for better quality
    adj_signal = trend / (vol_smooth + 1e-9)
    
    # 5. Temporal Smoothing: Apply 90-day EMA to reduce churn
    # Increasing the window to 90 days forces the factor to capture persistent alpha
    # rather than high-frequency noise, effectively reducing annual signal turnover.
    final_factor = EMA(adj_signal, 90)

    # Cross-sectional normalization: Ensure output is distribution-stable
    # Ranking ensures that returns are bounded cross-sectionally for the portfolio engine
    return RANK(final_factor)