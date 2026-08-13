from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, TS_STD, ZSCORE, RANK, TS_MAX, EMA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    # Using adjusted close where available for returns, or close for price levels
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Microstructure: VWAP-Close pressure normalized by ZSCORE
    vwap_pressure = ZSCORE((vwap - c) / (c + 1e-9))

    # 2. Corwin-Schultz spread proxy: High/Low ratio as liquidity risk premium
    # Captures intraday range pressure, standard proxy for spread/illiquidity
    cs_spread = RANK((np.log(h / l + 1e-9)**2) / (4.0 * np.log(2.0)))

    # 3. Overnight component: Gap risk filtered by relative volume
    gap = (o / c.shift(1)) - 1.0
    rel_vol = val / TS_MEAN(val, 60).replace(0.0, np.nan)
    overnight_gap = RANK(gap) * RANK(rel_vol)

    # 4. Momentum trend: 60-day window for stability
    trend_signal = RANK(ret.rolling(60).sum())

    # 5. Long-term trend anchor: Distance to 252-day high
    dist_to_high = RANK((c / TS_MAX(h, 252).replace(0.0, np.nan)) - 1.0)

    # 6. Composite signal: additive combination with liquidity-risk component
    raw_signal = trend_signal + vwap_pressure + overnight_gap + dist_to_high - 0.5 * cs_spread

    # 7. Regime-aware volatility scaling: optimized to 60-day window for agility
    # Faster window allows adjustment to rapid market regime shifts
    hist_vol = TS_STD(ret, 60).replace(0.0, np.nan)
    vol_adjusted = raw_signal / (hist_vol + 1e-9)

    # 8. Final factor: Faster 5-bar smoothing for improved responsiveness
    # Reduced autocorrelation by lowering the linear decay window
    final_factor = DECAYLINEAR(ZSCORE(vol_adjusted), 5)
    return final_factor