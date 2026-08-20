from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN, EMA, RSQUARE_T, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data to wide format for cross-sectional processing
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = c.shift(1)
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Microstructure: Corwin-Schultz spread proxy (60-day) for friction measurement
    hl_ratio = np.log((high / (low + 1e-9)).clip(1.0, 5.0)) ** 2
    cs_spread = hl_ratio.rolling(60).mean()

    # 2. Abnormal Turnover: Liquid shock detection using 20-day mean
    abnormal_turnover = turnover / (TS_MEAN(turnover, 20) + 1e-9)

    # 3. Path Quality: Trend persistence using R-squared of the 20-day price path
    trend_consistency = RSQUARE_T(c, 20)

    # 4. Overnight Alpha: Log gap return (New Mechanism) to capture overnight premiums
    gap = np.log(o / (prev_c + 1e-9))

    # 5. Macro Regime: Market trend filter based on sign of 60-day EMA direction
    mkt_ema_fast = EMA(mkt_ret, 60)
    regime_mask = np.sign(mkt_ema_fast)

    # 6. Raw Alpha Construction: Additive components for microstructure and trend factors
    # Combined with new overnight gap factor (0.3 weight)
    raw_signal = (-0.4 * RANK(cs_spread)) + (-0.3 * RANK(abnormal_turnover)) + (0.5 * RANK(trend_consistency)) + (0.3 * RANK(gap))
    raw_signal = raw_signal * regime_mask

    # 7. Final Smoothing: 45-day DECAYLINEAR to lower churn while keeping signal fresh
    # Reduced window from 60 to 45 to address high signal_turnover_ann
    smoothed_signal = DECAYLINEAR(raw_signal, 45)

    # Return final cross-sectional rank for execution
    return RANK(smoothed_signal)