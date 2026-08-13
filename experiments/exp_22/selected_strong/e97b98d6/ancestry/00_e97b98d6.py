from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_STD, ZSCORE, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations; using past-only data constraints
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Overnight gap signal: captures sentiment using volume-conviction scaling
    prev_c = c.shift(1)
    gap = (o / prev_c) - 1.0
    rel_vol = val / TS_MEAN(val, 60).replace(0.0, np.nan)
    overnight_gap = RANK(gap) * RANK(rel_vol)

    # 2. Corwin-Schultz spread proxy: microstructure signal to capture liquidity risk
    # High/low ratio is a robust proxy for bid-ask spread pressure
    hl_ratio = (np.log(h / l)**2) / (4.0 * np.log(2.0))
    micro_spread = RANK(hl_ratio)

    # 3. Momentum trend signal: 5-day momentum as a more responsive trend anchor
    # Squaring the trend captures non-linear acceleration patterns
    trend_signal = RANK(ret.rolling(5).sum().pow(2))

    # 4. Composite signal generation: additive combination of structural anomalies
    # Rank-based standardization ensures balanced contribution to the final ranking
    raw_signal = trend_signal + overnight_gap - micro_spread

    # 5. Regime-aware scaling: 60-day volatility normalization
    # 60-day window improves adaptability to market regime shifts
    hist_vol = TS_STD(ret, 60).replace(0.0, np.nan)
    vol_adjusted = raw_signal / (hist_vol + 1e-9)

    # 6. Final smoothing: faster 3-bar decay to increase responsiveness and reduce persistence
    # Capping ZSCORE at +/- 3 preserves tail sensitivity while reducing outlier impact
    norm_signal = ZSCORE(vol_adjusted).clip(-3, 3)
    return RANK(DECAYLINEAR(norm_signal, 3))