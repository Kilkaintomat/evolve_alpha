from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_MAX, TS_MIN, TS_STD, REGBETA, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data for cross-sectional operations
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # Microstructure friction: Corwin-Schultz-like spread proxy
    #Captures liquidity risk premiums; shorter windows reduce style correlation
    h_lo = (np.log(h / lo)) ** 2
    h_lo_2 = (np.log(h.shift(1) / lo.shift(1))) ** 2
    spread = EMA(h_lo + h_lo_2, 5)

    # Volume-Price trend: divergence between VWAP and Close
    # High values indicate price pressure relative to typical intraday execution
    vpt = (c - vwap) / c.replace(0, np.nan)

    # Momentum component with 60-day horizon
    # Use rank-based distance to avoid extreme outliers
    rng = (TS_MAX(h, 60) - TS_MIN(lo, 60)).replace(0.0, np.nan)
    pos = (c - TS_MIN(lo, 60)) / rng

    # Beta residualization: isolate stock-specific alpha
    beta = REGBETA(ret, mkt, 60)
    resid = ret - (beta * mkt)

    # Combine factors: momentum * liquidity * volume-trend
    # Normalizing via RANK ensures cross-sectional stability and outlier robustness
    raw_signal = RANK(pos) * RANK(vpt) / (RANK(spread) + 1e-9)

    # Final signal decay: 15-bar EMA reduces turnover while maintaining sensitivity
    # This balances the need for low churn with the need for regime responsiveness
    signal = EMA(raw_signal, 15)

    # Apply beta-neutralization: force the factor to align with idiosyncratic returns
    # Multiplying by residue directionality helps the ranking prioritize alpha-rich names
    final_factor = signal + RANK(resid.shift(1))

    return final_factor