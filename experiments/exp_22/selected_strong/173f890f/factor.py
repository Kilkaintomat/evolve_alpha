from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_MAX, TS_MIN, REGBETA, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking raw data: core price and volume inputs
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Trend Component: 30-day range positioning
    # Captures persistence of the price trend relative to the local range
    rng = (TS_MAX(h, 30) - TS_MIN(l, 30)).replace(0.0, np.nan)
    trend = (c - TS_MIN(l, 30)) / rng
    
    # 2. Microstructure: Intraday pressure (Close vs VWAP) and Overnight Gap
    # Captures short-term mean-reversion and structural inefficiency (gap)
    pressure = c / vwap
    gap = (o / c.shift(1)) - 1.0
    
    # 3. Risk Adjustment: Reactive Parkinson Volatility
    # 5-day window to quickly penalize spikes in lottery-like volatility
    park = (np.log(h / l) ** 2) / (4 * np.log(2))
    vol_scale = EMA(park, 5).pow(0.5)
    
    # 4. Composite signal construction
    # Combining trend and microstructure, then penalizing by volatility
    # SIGNEDPOWER applied to sharpen tails cross-sectionally
    raw_alpha = (RANK(trend) - RANK(pressure) + RANK(gap)) / (vol_scale + 1e-6)
    
    # 5. Beta-neutralization
    # Removing market-beta exposure to isolate idiosyncratic performance
    beta = REGBETA(ret, mkt, 252)
    alpha_res = raw_alpha - (beta.shift(1) * RANK(mkt))
    
    # 6. Smoothing and final cross-sectional rank
    # Short-span EWM for responsiveness, aligned with T+2 execution lag
    return RANK(EMA(alpha_res, 5))