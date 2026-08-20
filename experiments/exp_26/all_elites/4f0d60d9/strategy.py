from __future__ import annotations
import pandas as pd
import numpy as np
from helper import REGBETA, EMA, ZSCORE, SHIFT, SIGNEDPOWER, TS_SUM

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    close_prev = SHIFT(close, 1)

    # 1. Residualized momentum to isolate idiosyncratic alpha
    # Use 252-day beta to estimate sensitivity to market and remove it
    beta = REGBETA(ret, mkt_ret, 252)
    residual_mom = (close / SHIFT(close, 22)) - 1 - (beta.shift(1) * mkt_ret.rolling(22).mean())

    # 2. Volatility-adjusted Overnight Gap
    # Scales the jump by turnover ratio to favor high-conviction events over noise
    gap = (open_p / (close_prev + 1e-9)) - 1
    volume_weight = turnover / (turnover.rolling(60).mean() + 1e-9)
    adj_gap = gap * volume_weight

    # 3. Abnormal Liquidity with non-linear amplification
    # SIGNEDPOWER(2) emphasizes high-liquidity spikes
    abnormal_vol = SIGNEDPOWER(ZSCORE(volume_weight), 2)

    # 4. Integrate components
    # Combine residualized trend, adjusted gap, and liquidity conviction
    raw_signal = ZSCORE(residual_mom) + ZSCORE(adj_gap) + abnormal_vol

    # 5. Smoothing with extended window
    # EMA(120) significantly reduces signal churn and turnover regularizer penalty
    smoothed_signal = EMA(raw_signal, 120)

    return ZSCORE(smoothed_signal)