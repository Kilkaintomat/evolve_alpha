from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_MAX, TS_MIN, EMA, ZSCORE, SIGNEDPOWER, TS_CORR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    # Using adj_close for momentum and close/open for gap analysis
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    shifted_c = c.shift(1)

    # 1. Trend component: Position relative to 30-day range
    rng = (TS_MAX(h, 30) - TS_MIN(l, 30)).replace(0.0, np.nan)
    trend_pos = (c - TS_MIN(l, 30)) / rng
    
    # 2. Microstructure component: Close relative to VWAP
    pressure = c / vwap

    # 3. Overnight Gap Component
    gap = (o / shifted_c) - 1.0
    
    # 4. Liquidity-beta correction: Sensitivity to market shocks
    # Measures return correlation to market moves as a liquidity proxy
    beta = REGBETA(ret, mkt_ret, 60)
    res_ret = ret - beta.shift(1) * mkt_ret
    liq_beta = TS_CORR(res_ret, mkt_ret, 20)

    # 5. Volatility normalization: Parkinson range volatility
    # Increased window to 25 to reduce noise, as suggested by lineage stats
    parkinson_vol = (np.log(h / l) ** 2) / (4 * np.log(2))
    vol_norm = EMA(parkinson_vol, 25).pow(0.5)
    
    # 6. Combined signal with liquidity-beta adjustment
    # Subtracting liq_beta avoids assets highly sensitive to market shocks
    raw_signal = (RANK(trend_pos) - RANK(pressure) + RANK(gap) - RANK(liq_beta)) / (vol_norm + 1e-9)
    
    # 7. Sharpening: concave SIGNEDPOWER to stabilize tails
    sharpened_signal = SIGNEDPOWER(raw_signal, 0.5)
    
    # 8. Smoothing: Faster EMA(10) to reduce decay lag and turnover
    return ZSCORE(EMA(sharpened_signal, 10))