from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core pricing and volume inputs
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = c.shift(1)
    vw = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Beta-neutral idiosyncratic return (20-day window)
    # Reduces sensitivity to broad market movements (beta exposure)
    beta = REGBETA(ret, mkt, 20)
    res_ret = ret - beta.shift(1) * mkt

    # 2. Execution pressure: Relative deviation from VWAP signaling intraday institutional pressure
    # Captured as ZSCORE to ensure stable cross-sectional distribution
    pressure = ZSCORE((c - vw) / (c + 1e-9))

    # 3. Overnight Gap: Capture information flow outside trading sessions 
    # Normalization by prev_c provides percentage change scale
    gap = ZSCORE(np.log(o / (prev_c + 1e-9)))

    # 4. Parkinson Volatility: Measure of intraday range volatility
    # Use raw logs squared to capture extreme moves without excessive suppression
    p_vol = (np.log(h + 1e-9) - np.log(l + 1e-9))**2
    vol_dampener = ZSCORE(p_vol)

    # 5. Signal Assembly: Combine components with additive logic
    # Using ZSCORE for each ensures equal weight contribution regardless of feature scale
    # We subtract vol_dampener as higher vol often correlates with lower risk-adjusted return
    raw_signal = ZSCORE(res_ret) + 0.5 * pressure + 0.5 * gap - 0.3 * vol_dampener

    # 6. Smoothing: Reduced window (10-day EMA) to capture short-term anomalies
    # This increases reactivity and reduces the lag identified in longer-window variants
    smoothed = EMA(raw_signal, 10)

    # Final cross-sectional ranking
    return RANK(smoothed)