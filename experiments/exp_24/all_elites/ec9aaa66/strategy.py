from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, REGBETA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs
    c = panel['adj_close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    v = panel['value'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Microstructure: VWAP-Midpoint pressure (mean reversion signal)
    # Midpoint captures intraday price center vs volume-weighted price
    midpoint = (h + l) / 2.0
    pressure = (midpoint - vwap) / (c + 1e-9)

    # 2. Liquidity: Amihud illiquidity to dampen high-noise/low-depth names
    # Extended to 63 days for more stable liquidity regime capturing
    amihud = (ret.abs() / (v + 1e-9)).rolling(63).mean()
    
    # 3. Path Quality: Volatility dampener for high-conviction signals
    # Penalyze high-volatility, low-conviction signals using 63-day std of the signal
    raw_signal = pressure * (1.0 - RANK(amihud))
    path_vol = raw_signal.rolling(63).std() + 1e-9
    conviction_signal = raw_signal / (1.0 + RANK(path_vol))

    # 4. Persistence: DecayLinear(252) balances responsiveness and churn
    # Increased window to 252 to reduce turnover regularizer penalty
    smoothed = DECAYLINEAR(conviction_signal, 252)

    # 5. Beta-neutralization: Dynamic 20-day REGBETA to strip systemic risk
    beta = REGBETA(ret, mkt, 20)
    res_alpha = smoothed - (beta.shift(1) * mkt)

    # Final cross-sectional rank for stable long-only book
    return RANK(res_alpha)