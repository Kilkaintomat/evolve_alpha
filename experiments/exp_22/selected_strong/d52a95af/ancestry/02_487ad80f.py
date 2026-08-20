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
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-contextual signal: USDRUB momentum to adjust for exogenous shocks
    # Captured as a rank-normalized trend filter to avoid regime-dependent noise
    usdrub_trend = RANK(usdrub / usdrub.shift(20) - 1.0)

    # 2. Overnight gap signal: captures sentiment using volume-conviction scaling
    prev_c = c.shift(1)
    gap = (o / prev_c) - 1.0
    # Use ADV (median turnover) for safer scaling against trending liquidity
    rel_vol = val / TS_MEAN(val, 60).replace(0.0, np.nan)
    overnight_gap = RANK(gap) * RANK(rel_vol)

    # 3. Corwin-Schultz spread proxy: microstructure signal to capture liquidity risk
    hl_ratio = (np.log(h / l)**2) / (4.0 * np.log(2.0))
    micro_spread = RANK(hl_ratio)

    # 4. Momentum trend signal: 20-day trend as a more stable anchor
    # Replacing 5-day squared return with 20-day sum to avoid overweighting noise
    trend_signal = RANK(ret.rolling(20).sum())

    # 5. Composite signal generation: additive combination
    # Macro-conditioned by the USDRUB trend to improve cross-regime consistency
    raw_signal = (trend_signal + overnight_gap - micro_spread) * usdrub_trend

    # 6. Regime-aware scaling: 60-day volatility normalization
    hist_vol = TS_STD(ret, 60).replace(0.0, np.nan)
    vol_adjusted = raw_signal / (hist_vol + 1e-9)

    # 7. Final smoothing: 20-bar decay to reduce annual turnover and sharpen RankIC persistent signal
    norm_signal = ZSCORE(vol_adjusted).clip(-3, 3)
    return RANK(DECAYLINEAR(norm_signal, 20))