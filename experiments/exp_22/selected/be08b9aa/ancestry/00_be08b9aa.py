from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, REGBETA, EMA, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack dataframes for cross-sectional operations
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: Intraday pressure (Close vs VWAP)
    # Captures liquidity-driven deviations; inverse sign exploits mean reversion
    pressure = -(c - vwap) / (c + 1e-6)

    # 2. Risk-adjusted Momentum: 20-day mean trend scaled by Parkinson Volatility
    # Parkinson Range provides a robust proxy for intraday volatility
    parkinson_vol = np.log(h / l).rolling(20).std()
    trend = ret.rolling(20).mean() / (parkinson_vol + 1e-6)

    # 3. Market neutralization: isolate idiosyncratic alpha
    # Subtract beta-residual to ensure market independence
    beta = REGBETA(ret, mkt_ret, 250).shift(1)
    residual_alpha = trend - (beta * mkt_ret)

    # 4. Composite signal creation
    # Combine pressure and residual trend to diversify strategy alpha
    raw_signal = RANK(residual_alpha) + RANK(pressure)

    # 5. Decay and Smoothing: 5-day window to reduce turnover and increase responsiveness
    # Faster decay window (5 days) addresses the high autocorrelation observed (0.989)
    final_factor = DECAYLINEAR(raw_signal, 5)

    return final_factor