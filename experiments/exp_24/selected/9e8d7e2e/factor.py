from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking raw data for cross-sectional processing
    adj_close = panel['adj_close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    prev_close = adj_close.shift(1)
    turnover = panel['turnover'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Idiosyncratic return extraction (Beta-neutrality)
    # Using a 63-day window for faster regime adaptation
    beta = REGBETA(ret, mkt_ret, 63)
    idiosyncratic_ret = ret - beta.shift(1) * mkt_ret

    # 2. Liquidity-adjusted Momentum
    # Using relative turnover (volume/shares) to normalize for liquidity impact
    # 1e-9 stabilization to handle days with extremely low trading activity
    liquidity_adj_ret = idiosyncratic_ret / (turnover + 1e-9)

    # 3. Structural Trend Signal
    # DecayLinear preserves recent information weight while smoothing noise
    smoothed_trend = DECAYLINEAR(liquidity_adj_ret, 120)

    # 4. Short-term Gap Reversal Signal
    # Captures immediate mean-reversion in overnight gaps
    gap_signal = -np.log(open_p / (prev_close + 1e-9))

    # 5. Combined Alpha Assembly
    # Smoothing the combined signal to balance turnover and reactivity
    combined_signal = (0.7 * smoothed_trend + 0.3 * gap_signal)

    # Final cross-sectional rank for long-only book participation
    # RANK ensures stable participation in the 50-stock liquidity universe
    return RANK(combined_signal)