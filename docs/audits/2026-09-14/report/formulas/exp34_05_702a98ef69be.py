from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, TS_STD, TS_MAX, TS_MIN, ZSCORE, REGBETA, RANK, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and index data for factor construction
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # Use 30-bar window to capture meaningful short-term cycles
    win = 30

    # Mean reversion signal relative to recent volatility
    # Scaled by inverse volatility to prioritize stable assets
    mean_rev = (c - TS_MEAN(c, win)) / (TS_STD(c, win) + 1e-12)

    # Stochastic channel position
    stoch = (c - TS_MIN(l, win)) / (TS_MAX(h, win) - TS_MIN(l, win) + 1e-12)

    # Combine rank-normalized signals to prevent outlier dominance
    # This ensures each signal has a balanced contribution to the final alpha
    combined = RANK(mean_rev) + RANK(stoch)

    # Neutralize systematic market risk using a 30-bar rolling beta
    # Beta neutralized residuals isolate idiosyncratic performance
    beta = REGBETA(ret, mkt, win)
    resid = combined - beta.shift(1) * mkt

    # Apply EMA(3) smoothing to reduce high-frequency noise and autocorrelation
    # This stabilizes the signal for daily-frequency rebalancing needs
    smoothed = EMA(resid, 3)

    # Standardize cross-sectionally to enforce a clean distribution
    return RANK(ZSCORE(smoothed))