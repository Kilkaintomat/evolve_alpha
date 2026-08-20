from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_STD, ZSCORE, TS_MEAN, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations; using past-only data constraints
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Behavioral anchoring signal: Price-to-high distance
    # Captures mean-reversion behavior relative to recent peak
    rolling_max = TS_MAX(h, 20)
    anchoring = 1.0 - (c / rolling_max.replace(0.0, np.nan))
    anchoring_rank = RANK(anchoring)

    # 2. Overnight gap signal: captures sentiment using volume-conviction scaling
    prev_c = c.shift(1)
    gap = (o / prev_c) - 1.0
    # Use ADV (median turnover) for safer scaling against trending liquidity
    # Using ZSCORE to preserve magnitude information in the cross-section
    rel_vol = val / TS_MEAN(val, 60).replace(0.0, np.nan)
    overnight_gap = ZSCORE(RANK(gap)) * ZSCORE(RANK(rel_vol))

    # 3. Corwin-Schultz spread proxy: microstructure signal to capture liquidity risk
    hl_ratio = (np.log(h / l)**2) / (4.0 * np.log(2.0))
    micro_spread = RANK(hl_ratio)

    # 4. Momentum trend signal: 20-day cumulative sum
    # Replacing high-noise daily returns with a more stable trend anchor
    trend_signal = RANK(ret.rolling(20).sum())

    # 5. Composite signal generation
    # Anchoring provides a behavioral anchor distinct from momentum/liquidity
    raw_signal = trend_signal + overnight_gap - micro_spread + anchoring_rank

    # 6. Regime-aware scaling: 60-day volatility normalization
    hist_vol = TS_STD(ret, 60).replace(0.0, np.nan)
    vol_adjusted = raw_signal / (hist_vol + 1e-9)

    # 7. Final smoothing: 12-bar decay to improve responsiveness and decrease autocorrelation
    # The shorter window reduces the lag and forces the model to adapt to new info
    norm_signal = ZSCORE(vol_adjusted).clip(-3, 3)
    return RANK(DECAYLINEAR(norm_signal, 12))