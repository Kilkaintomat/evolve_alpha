from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, REGBETA, SHIFT, TS_STD, TS_MEAN, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    adj_c = panel['adj_close'].unstack('secid')
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # Calculate beta-neutral idiosyncratic returns (252-day window)
    # Beta-neutralization is crucial for idiosyncratic signal isolation
    beta = REGBETA(ret, mkt_ret, 252)
    res_ret = ret - beta.shift(1) * mkt_ret

    # Normalize gap using a 60-bar standard deviation to filter transient noise
    # A longer window (60) makes the normalization more robust than 20
    gap = (o / SHIFT(c, 1)) - 1
    gap_vol = TS_STD(gap, 60) + 1e-9
    norm_gap = gap / gap_vol

    # Identify institutional volume shocks using 60-day turnover mean
    # Abnormal volume helps target mean reversion in high-liquidity shock regimes
    abnormal_vol = turnover / (TS_MEAN(turnover, 60) + 1e-9)

    # Combine idiosyncratic momentum (EMA 60) with gap-based reversal
    # Smoothing the idiosyncratic component reduces churn
    idiosyncratic_momentum = EMA(res_ret, 60)
    raw_signal = idiosyncratic_momentum - (norm_gap * abnormal_vol)

    # Use 100-bar DECAYLINEAR to enforce long-term ranking stability
    # Higher smoothing is necessary to keep turnover regularizer in check
    smoothed_signal = DECAYLINEAR(raw_signal, 100)

    # Return ZSCORE to ensure robust, rank-based cross-sectional ordering
    return ZSCORE(smoothed_signal)