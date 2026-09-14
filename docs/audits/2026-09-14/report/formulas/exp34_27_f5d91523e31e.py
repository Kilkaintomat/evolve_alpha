from __future__ import annotations
import pandas as pd
from helper import TS_MAX, TS_MIN, REGBETA, ZSCORE, TS_STD, RANK, DELTA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data into wide format for cross-sectional operations
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # Long-term channel for mean-reversion context (90 bars)
    lookback = 90
    stoch = (c - TS_MIN(lo, lookback)) / (TS_MAX(h, lookback) - TS_MIN(lo, lookback) + 1e-12)

    # Short-term momentum component for increased responsiveness (20 bars)
    mom = (c - TS_MEAN(c, 20)) / (TS_STD(c, 20) + 1e-12)

    # Add a RANK(DELTA) term to increase turnover and force signal updates
    # This prevents the signal from becoming too stale/persistent
    turnover_force = RANK(DELTA(c, 1))

    # Combine signals: Stochastic + Momentum + Turnover Force
    raw_combined = stoch + mom + turnover_force

    # Volatility adjustment: scale by inverse of 30-bar return std to stabilize intensity
    vol_scaler = 1.0 / (TS_STD(ret, 30) + 1e-12)
    scaled_signal = raw_combined * vol_scaler

    # Neutralize beta with a 30-bar window for faster adaptation to regime changes
    # Using 30 bars instead of 50 improves capture of recent market correlations
    beta = REGBETA(scaled_signal, mkt, 30)
    beta_neutral_signal = scaled_signal - (beta * mkt)

    # Final cross-sectional normalization for robust ranking
    return ZSCORE(beta_neutral_signal)