from __future__ import annotations
import pandas as pd
import numpy as np
from helper import REGBETA, EMA, ZSCORE, SHIFT, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack dataframes for cross-sectional processing
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    value = panel['value'].unstack('secid')
    close = panel['close'].unstack('secid')

    # 1. Calculate idiosyncratic residual returns using a 63-bar lookback
    # This isolates firm-specific moves while ignoring market-wide beta noise
    beta = REGBETA(ret, mkt_ret, 63)
    resid_ret = ret - beta.shift(1) * mkt_ret

    # 2. Amihud-style liquidity impact: absolute daily return scaled by ruble turnover
    # This identifies stocks where trading volume corresponds to high price sensitivity
    # Adding 1e-12 to the denominator ensures numeric stability
    amihud = np.abs(resid_ret) / (value + 1e-12)

    # 3. Liquidity-weighted idiosyncratic return signal
    # We use the inverse of the smoothed amihud to favor stocks with low impact
    # This filters out illiquid assets susceptible to price manipulation
    avg_amihud = EMA(amihud, 120)
    raw_signal = resid_ret / (avg_amihud + 1e-12)

    # 4. Smoothing via a 180-day EMA to ensure long-term persistence
    # Increasing the window size significantly reduces signal turnover
    # and meets the structural target for slow, stable rankings
    smoothed_factor = EMA(raw_signal, 180)

    # 5. Cross-sectional normalization for the ranking harness
    # ZSCORE transforms the wide factor matrix into a per-bar rankable scale
    return ZSCORE(smoothed_factor)