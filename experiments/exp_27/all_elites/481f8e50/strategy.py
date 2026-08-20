from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, REGBETA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    c_prev = c.shift(1)
    v = panel['volume'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Microstructure Pressure: Parkinson-normalized intraday change
    # Uses high/low range to scale price pressure across assets with different volatility profiles
    parkinson_vol = (np.log(h / l + 1e-9)**2) / (4 * np.log(2))
    vol_adj = parkinson_vol.rolling(60).mean().pow(0.5) + 1e-6
    intraday_pressure = (c - o) / vol_adj

    # 2. Overnight Gap: Incorporate overnight information flow
    gap = (o / c_prev) - 1

    # 3. Liquidity weighting: Turnover / range volatility
    # Proxies 'conviction' by weighting price action by volume relative to range
    turnover = panel['turnover'].unstack('secid')
    liquidity_weight = turnover / (parkinson_vol.rolling(60).mean() + 1e-4)

    # 4. Beta Residualization: Isolate idiosyncratic skill
    beta = REGBETA(ret, mkt, 250)
    residual = ret - beta.shift(1) * mkt

    # 5. Macro conditioning: USDRUB trend modulation (60-day)
    usdrub_trend = np.sign(usdrub - usdrub.shift(60))

    # 6. Composite Signal construction
    # Combining microstructure pressure, overnight gaps, and residual trend, modulated by FX
    raw_signal = ((intraday_pressure + gap) * liquidity_weight + residual) * usdrub_trend

    # 7. Smoothing: DECAYLINEAR to balance turnover cost vs alpha decay
    # Short window (20 bars) to capture microstructure alpha before it vanishes
    smoothed = DECAYLINEAR(raw_signal, 20)

    # Final cross-sectional ranking
    # ZSCORE/RANK ensures stable cross-sectional weights for B2 book projection
    return ZSCORE(RANK(smoothed))