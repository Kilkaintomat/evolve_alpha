from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, TS_SUM, ZSCORE, SHIFT, RANK, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core features
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    imoex_ret = panel['mkt_ret'].unstack('secid')
    c_lag = SHIFT(c, 1)

    # 1. Macro-conditioned Overnight Gap: Use FX trend to modulate sign
    gap = (o / c_lag) - 1
    usdrub_trend = (usdrub / SHIFT(usdrub, 10)) - 1
    gap_modulated = gap * np.sign(usdrub_trend) # Adjust gap sign based on FX trend regime

    # 2. Intraday Pressure: mean-reversion signal
    intraday = (c / (vwap + 1e-12)) - 1

    # 3. Abnormal Volume: normalized liquidity intensity with dynamic clipping
    avg_vol = TS_SUM(v, 60) / 60
    abnormal_vol = (v / (avg_vol + 1e-12)).clip(upper=5.0)

    # 4. Rank-based Blending: Use ranks to avoid outlier skew in linear combinations
    alpha_raw = RANK(gap_modulated) * 0.5 + RANK(intraday) * 0.5
    alpha_vol = alpha_raw * abnormal_vol
    
    # 5. Smoothing signal to reduce turnover
    smoothed = EMA(alpha_vol, 60)
    
    # 6. Adaptive Turn-over Penalty: Scale by market volatility
    # Higher IMOEX volatility triggers stronger smoothing/penalties to prevent churn
    mkt_vol = TS_STD(imoex_ret, 20)
    z_signal = ZSCORE(smoothed)
    rank_signal = RANK(z_signal)
    diff = (z_signal - SHIFT(z_signal, 1)).abs() / (TS_STD(z_signal, 20) + 1e-12)
    
    # Use mkt_vol to scale the penalty dynamically
    penalty_weight = 0.5 * (1 + mkt_vol * 10)
    return rank_signal - penalty_weight * RANK(diff)