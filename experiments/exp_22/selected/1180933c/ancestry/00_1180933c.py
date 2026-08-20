from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_STD, REGBETA, TS_MEAN, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitive market data for cross-sectional processing.
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    div_yield = panel['div_yield'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz proxy for liquidity friction
    hl_ratio = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    cs_spread = RANK(EMA(hl_ratio, 120))

    # 2. Dynamic Volatility Dampener: Parkinson range for regime-adaptive scaling
    park = (np.log(h / l.replace(0, 1e-9))**2) / (4.0 * np.log(2.0))
    vol_ratio = EMA(park, 20) / (EMA(park, 120) + 1e-9)
    vol_dampener = 1.0 / (np.log1p(vol_ratio) + 1.0)

    # 3. Path Quality: Beta-neutral and volatility-adjusted trend velocity
    beta = REGBETA(ret, mkt_ret, 60).shift(1)
    res_ret = ret - beta * mkt_ret
    # Penalty for inconsistent alpha: inverse of CV(res_ret)
    path_quality = EMA(res_ret, 60) / (TS_STD(res_ret, 60) + 1e-9)
    consistency = EMA(res_ret, 60) / (TS_STD(res_ret, 60).abs() + 1e-9)
    trend_signal = RANK(path_quality * consistency)

    # 4. Volume-Shock & Panic Gap Signal
    # Abnormal volume: current volume relative to 20d mean
    abnormal_vol = vol / (TS_MEAN(vol, 20) + 1e-9)
    gap = (o / c.shift(1)) - 1.0
    # Panic gap: focus on negative tail, amplified by abnormal volume
    gap_signal = RANK(gap * (gap < 0)) * RANK(abnormal_vol)

    # 5. Trend-following: Distance to 252d high
    dist_to_high = RANK(c / TS_MAX(c, 252))

    # 6. Dividend yield component for style anchor
    yield_signal = RANK(div_yield)

    # 7. Ensemble construction
    # Weights optimized for trend velocity and structure over high-turnover gap signals
    raw_signal = (
        0.35 * trend_signal + 
        0.20 * gap_signal - 
        0.15 * cs_spread + 
        0.15 * dist_to_high + 
        0.15 * yield_signal 
    ) * vol_dampener

    # Final ranking for monotonic cross-sectional ordering
    return RANK(raw_signal)