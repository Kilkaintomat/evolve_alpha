from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA, ZSCORE, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c_prev = c.shift(1)
    v = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    tr = panel['turnover'].unstack('secid')
    dy = panel['div_yield'].unstack('secid')

    # 1. Beta-neutralization (30-day window for regime-awareness)
    beta = REGBETA(ret, mkt_ret, 30)
    res_ret = ret - beta.shift(1) * mkt_ret

    # 2. Liquidity-adjusted alpha (Amihud variant)
    tr_med = tr.rolling(60).median() + 1e-9
    rel_tr = tr / tr_med
    amihud_score = res_ret / (v + 1e-9) * (1.0 + 0.5 * ZSCORE(rel_tr))

    # 3. Microstructure Gap Filter to mitigate style overcrowding
    gap_risk = (o / c_prev) - 1.0
    gap_filter = 1.0 - RANK(gap_risk.abs())

    # 4. Volatility-of-Volatility using rank-based dampening for robustness
    parkinson = np.log(h / (l + 1e-9))**2
    vol_of_vol = parkinson.rolling(20).std()
    # Using rank-based normalization instead of ZSCORE to handle volatility outliers effectively
    vol_dampener = 1.0 - RANK(vol_of_vol)

    # 5. Price-Volume Divergence Filter (60-day window to reduce signal churn)
    pv_div = TS_CORR(ret, v, 60)

    # 6. Combined synthesis with style-diversifying components
    combined_signal = amihud_score * vol_dampener * (1.0 + 0.2 * RANK(dy) + 0.3 * ZSCORE(pv_div)) * gap_filter

    # 7. Adaptive Smoothing (90-bar EMA to force low annual turnover)
    # EMA is preferred over DecayLinear here to curb churn and improve rank autocorrelation
    smoothed_trend = EMA(combined_signal, 90)

    return RANK(smoothed_trend)