from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, REGBETA, SHIFT, TS_STD, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    adj_c = panel['adj_close'].unstack('secid')
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    lo = panel['low'].unstack('secid')
    hi = panel['high'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # Calculate Parkinson volatility for long-term noise scaling
    parkinson_vol = (hi / (lo + 1e-9)).rolling(252).mean()

    # Normalize overnight gaps by 120-bar volatility to filter noise
    gap = (o / SHIFT(c, 1)) - 1
    gap_vol = TS_STD(gap, 120) + 1e-9
    norm_gap = gap / gap_vol

    # Identify abnormal volume as a signal of institutional exhaustion
    # Uses 60-day turnover mean as a robust liquidity benchmark
    abnormal_vol = turnover / (TS_MEAN(turnover, 60) + 1e-9)

    # Beta-residualization to isolate stock-specific idiosyncratic momentum
    beta = REGBETA(ret, mkt_ret, 250)
    res_ret = ret - beta.shift(1) * mkt_ret

    # Combine idiosyncratic momentum, gap reversal, and volume exhaustion
    # Scaled by the inverse of long-term parkinson volatility
    raw_signal = (res_ret - norm_gap * abnormal_vol) / (parkinson_vol + 1e-9)

    # Smoothing: 60-bar EMA to enforce persistence and lower turnover penalty
    # The previous 20-bar decay was too fast for stable long-only book execution
    smoothed_alpha = EMA(raw_signal, 60)

    # Return ZSCORE to ensure robust cross-sectional ranking
    return ZSCORE(smoothed_alpha)