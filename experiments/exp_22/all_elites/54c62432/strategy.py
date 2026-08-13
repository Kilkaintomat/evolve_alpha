from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_MEAN, DECAYLINEAR, ZSCORE, TS_STD, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking raw data
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['vwap'].unstack('secid').replace(0, np.nan)
    val = panel['value'].unstack('secid').replace(0, 1e-9)
    ret = panel['ret'].unstack('secid')
    u = panel['usdrub'].unstack('secid')

    # 1. Microstructure: VWAP pressure smoothed to reduce turnover.
    # Using a 21-day decay window instead of 5 to capture medium-term institutional flow.
    liq_dev = (c / v) - 1.0
    vwap_pressure = DECAYLINEAR(ZSCORE(liq_dev), 21)

    # 2. Overnight Sentiment: Filtered by relative volume to isolate institutional gaps.
    gap = (o / c.shift(1)) - 1.0
    rel_vol = val / TS_MEAN(val, 60)
    overnight_sentiment = RANK(gap) * RANK(rel_vol)

    # 3. Macro Regime: USDRUB interaction to condition overnight sentiment.
    # Capturing sensitivity to FX-driven risk-off states.
    fx_trend = (u / u.shift(20)) - 1.0
    regime_aware_gap = overnight_sentiment * fx_trend

    # 4. Composite signal creation with volatility dampening.
    # We combine microstructure and macro-aware sentiment, then normalize by volatility.
    raw_signal = -0.6 * vwap_pressure + 0.4 * ZSCORE(regime_aware_gap)
    
    # Volatility normalizer to prevent high-vol days from skewing cross-sectional ranks.
    vol_scale = TS_STD(ret, 60).replace(0, 1e-9)
    scaled_signal = raw_signal / vol_scale

    # 5. Final ranking for long-only book stability.
    return RANK(scaled_signal)