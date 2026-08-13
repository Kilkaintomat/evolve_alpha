from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, TS_STD, ZSCORE, RANK, TS_MAX, EMA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data efficiently for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Microstructure: Normalized VWAP-Close pressure using RANK for robustness
    # Rank-based ZSCORE prevents extreme price outliers from skewing the signal
    vwap_pressure = ZSCORE(RANK((vwap - c) / (c + 1e-9)))

    # 2. Overnight component: Gap risk filtered by relative volume conviction
    gap = (o / c.shift(1)) - 1.0
    rel_vol = val / TS_MEAN(val, 60).replace(0.0, np.nan)
    overnight_gap = RANK(gap) * RANK(rel_vol)

    # 3. Momentum trend: Short-term trend capture (60-day)
    trend_signal = RANK(ret.rolling(60).sum())

    # 4. Parkinson range: Volatility-of-volatility proxy for regime awareness
    # Replaced redundant long-term high anchor with a local volatility regime indicator
    parkinson = (np.log(h / l + 1e-9)**2) / (4.0 * np.log(2.0))
    vol_regime = RANK(EMA(parkinson, 20))

    # 5. Composite signal: additive combination of diversified structural signals
    raw_signal = trend_signal + vwap_pressure + overnight_gap - 0.5 * vol_regime

    # 6. Regime-aware volatility scaling (60-day window for faster adaptation)
    # 60-day window allows the factor to catch up with recent market shifts quicker than 252
    hist_vol = TS_STD(ret, 60).replace(0.0, np.nan)
    vol_adjusted = raw_signal / (hist_vol + 1e-9)

    # 7. Final factor: 5-bar smoothing for improved responsiveness and reduced lag
    final_factor = DECAYLINEAR(ZSCORE(vol_adjusted), 5)
    return final_factor