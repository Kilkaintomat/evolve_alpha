from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA, TS_STD, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector processing across the security universe
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Residual Momentum: 30-day window for faster trend capture, beta-neutralized
    # Uses 30d rolling mean to capture short-term trend strength.
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    trend = res_ret.rolling(30).mean() / (res_ret.rolling(30).std() + 1e-9)

    # 2. Volatility Dampener: 10d Parkinson range for quicker regime-adaptive scaling
    # Shortened window from 20d to 10d to reduce lag in volatility assessment.
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_dampener = 1.0 / (EMA(park, 10) + 1e-9)

    # 3. Microstructure: Amihud liquidity shock
    # Measures idiosyncratic liquidity risk to isolate structural microstructure anomalies.
    amihud = (res_ret.abs() / v.replace(0, 1e-9)).replace([np.inf, -np.inf], np.nan)
    amihud_shock = (amihud / TS_MEAN(amihud.fillna(method='ffill'), 60)) - 1.0

    # 4. Overnight Gap: Capture panic-selling reversals
    # Diversifies alpha away from trend-following by looking at overnight price gaps.
    gap = (o / c.shift(1)) - 1.0
    gap_signal = RANK(EMA(gap, 20))

    # 5. Composite signal construction: blend momentum, liquidity-shock, and gap
    # Volatility-dampened trend combined with liquidity risk and overnight signals.
    raw_signal = (0.5 * trend - 0.25 * amihud_shock + 0.25 * gap_signal) * vol_dampener

    # 6. Final cross-sectional ranking
    # Direct ranking without secondary smoothing to maximize signal information horizon.
    return RANK(raw_signal)