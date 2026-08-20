from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector processing across the cross-section
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # 1. Residual return for beta-neutrality
    beta = REGBETA(ret, mkt, 252).shift(1)
    res_ret = ret - beta * mkt
    
    # 2. Parkinson Volatility Dispersion (Structural risk premium)
    # Captures intraday range as a proxy for idiosyncratic volatility
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_disp = RANK(park)
    
    # 3. Overnight Gap Reversal (Microstructure alpha)
    # Captures mean reversion of overnight information
    prev_c = c.shift(1)
    gap = (o - prev_c) / prev_c.replace(0, 1e-9)
    gap_rev = -RANK(gap)

    # 4. Short-term Trend Strength (Reactivity component)
    # Using 10d window to replace the sluggish 40d trend
    trend_strength = EMA(res_ret, 10) / (TS_STD(res_ret, 10) + 1e-9)
    trend = RANK(trend_strength)

    # 5. Composite signal: Fusing volatility dispersion, gap reversal, and fast trend
    # Weights balanced to improve RankIC and signal reactivity
    raw_alpha = 0.4 * trend + 0.3 * gap_rev + 0.3 * vol_disp

    # 6. Final Ranking with reduced smoothing
    # Reducing EMA window from 12 to 5 to force reactivity and reduce lag
    return RANK(EMA(raw_alpha, 5))