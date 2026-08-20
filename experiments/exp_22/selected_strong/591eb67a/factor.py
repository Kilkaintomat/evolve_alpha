from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, TS_STD, ZSCORE, RANK, TS_MAX, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Microstructure: VWAP-Close pressure normalized by ZSCORE
    vwap_pressure = ZSCORE((vwap - c) / (c + 1e-9))

    # 2. Overnight component: Gap risk filtered by relative volume
    gap = (o / c.shift(1)) - 1.0
    rel_vol = val / TS_MEAN(val, 60).replace(0.0, np.nan)
    overnight_gap = RANK(gap) * RANK(rel_vol)

    # 3. Microstructure: Corwin-Schultz spread proxy for liquidity-risk premia
    # Logic: Uses daily high/low range to estimate bid-ask bounce; higher values indicate lower liquidity/higher risk
    hl_ratio = (np.log(h / l)**2) / (4.0 * np.log(2.0))
    liquidity_risk = RANK(hl_ratio)

    # 4. Momentum trend: 60-day sum to capture persistent price trends
    trend_signal = RANK(ret.rolling(60).sum())

    # 5. Long-term trend anchor: Distance to 252-day high
    dist_to_high = RANK((c / TS_MAX(h, 252).replace(0.0, np.nan)) - 1.0)

    # 6. Composite signal: additive combination of structural signals
    # Added liquidity_risk as a dampener to high-risk/low-liquidity assets
    raw_signal = trend_signal + vwap_pressure + overnight_gap + dist_to_high - liquidity_risk

    # 7. Regime-aware volatility scaling (60-day window)
    # Switched from 252 to 60 days to adapt faster to recent market volatility shifts
    hist_vol = TS_STD(ret, 60).replace(0.0, np.nan)
    vol_adjusted = raw_signal / (hist_vol + 1e-9)

    # 8. Final factor: DECAYLINEAR smoothing with 5-bar window for improved responsiveness
    # Reduced window from 10 to 5 bars to lower autocorrelation and improve signal decay
    final_factor = DECAYLINEAR(ZSCORE(vol_adjusted), 5)
    return final_factor