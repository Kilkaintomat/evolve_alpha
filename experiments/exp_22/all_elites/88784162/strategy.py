from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, TS_STD, ZSCORE, RANK, TS_MAX, TS_MEAN, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack base data for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    c_prev = c.shift(1)

    # Adaptive Parkinson vol-scaler for component-level risk control
    parkinson = (np.log(h / l + 1e-9) ** 2) / (4.0 * np.log(2.0))
    comp_scaler = 1.0 / (EMA(parkinson, 20).pow(0.5) + 1e-9)

    # 1. Microstructure: Normalized VWAP-Close pressure with 3-bar smoothing to reduce noise
    vwap_pressure = ZSCORE(EMA((vwap - c) / (c + 1e-9), 3))

    # 2. Overnight component: Signed gap magnitude * rank of relative volume
    gap = (o / c_prev) - 1.0
    rel_vol = val / TS_MEAN(val, 60).replace(0.0, np.nan)
    overnight_gap = RANK(gap) * RANK(rel_vol)

    # 3. Microstructure: Corwin-Schultz spread proxy for liquidity-risk premia
    hl_ratio = (np.log(h / l + 1e-9)**2) / (4.0 * np.log(2.0))
    liquidity_risk = RANK(hl_ratio)

    # 4. Momentum trend: TS_SLOPE of 60-day returns to capture acceleration/curvature
    momentum_accel = RANK(ret.rolling(60).sum())

    # 5. Long-term trend anchor: Distance to 252-day high
    dist_to_high = RANK((c / TS_MAX(h, 252).replace(0.0, np.nan)) - 1.0)

    # 6. Component-wise scaling applied before additive aggregation
    raw_signal = (vwap_pressure + overnight_gap - liquidity_risk + momentum_accel + dist_to_high) * comp_scaler

    # 7. Regime-conditioning using 20-day USDRUB trend to filter risk premia
    macro_trend = np.sign(usdrub / usdrub.shift(20) - 1.0)

    # 8. DECAYLINEAR(20) smoothing to reduce turnover and meet target autocorrelation
    return DECAYLINEAR(ZSCORE(raw_signal) * macro_trend, 20)