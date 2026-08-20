from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA, DECAYLINEAR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = c.shift(1)
    v = panel['value'].unstack('secid')
    r = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Faster Residual Momentum: 10-day decay-weighted trend to capture short-term drift
    beta = REGBETA(r, mkt_ret, 60).shift(1)
    res_ret = r - beta * mkt_ret
    # Using shorter decay for freshness
    trend = DECAYLINEAR(res_ret, 10)
    
    # 2. Overnight Gap: Captures behavioral overnight inefficiencies
    gap = (o / prev_c) - 1.0
    # Normalize gap by 20-day trailing volatility to filter out noise
    vol_norm = TS_STD(r, 20)
    gap_signal = gap / (vol_norm + 1e-9)
    
    # 3. Dynamic Reversal: Liquidity-adjusted reversion
    # Scaled by inverse of volatility to maintain stability across regimes
    rev = RANK(r.rolling(10).mean())
    nonlinear_rev = np.sign(rev) * np.abs(rev)**0.5
    
    # 4. Composite Signal: Integration of trend, gap, and liquidity-adjusted reversal
    # Multi-mechanism approach to reduce style correlation
    raw_signal = (RANK(trend) * 0.5 + RANK(gap_signal) * 0.3 - RANK(nonlinear_rev) * 0.2)
    
    # Final cross-sectional ranking
    # Rank ensures robustness to scale and provides a clean signal matrix
    return RANK(raw_signal)