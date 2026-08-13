from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, ZSCORE, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    # c: close, v: vwap, val: value turnover, vol: volume
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Microstructure: Intraday reversal (Divergence from VWAP)
    # Divergence signal captures price overextension relative to volume-weighted average
    divergence = (c - v) / c

    # 2. Microstructure: Overnight gap component
    # Captured as the log return from yesterday's close to today's open
    gap = np.log(o / SHIFT(c, 1))

    # 3. Liquidity weighting to prioritize high-conviction participation
    # Using rolling median-like participation to stabilize the signal
    participation = val / (vol + 1e-9)

    # 4. Composite signal generation
    # Combining divergence and gap, scaled by participation
    raw_signal = (divergence - 0.5 * gap) * participation

    # 5. Continuous Trend Filter
    # Replaced binary SIGN with a 60-day ZSCORE to provide a smooth, 
    # volatility-normalized bias against long-term trends.
    trend_z = ZSCORE(EMA(ret, 60)) 
    final_signal = raw_signal * (-trend_z)

    # 6. Smoothing: Apply 20-bar EMA to improve signal persistence
    # Increased window to 20 to lower annual signal turnover and reduce costs
    return EMA(final_signal, 20)