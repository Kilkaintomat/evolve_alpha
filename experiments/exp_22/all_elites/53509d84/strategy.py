from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, TS_STD, ZSCORE, RANK, EMA, TS_MEAN, TS_MAX

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core market data
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: VWAP-Close pressure (mean reversion)
    # ZSCORE keeps the signal scale-invariant
    vwap_pressure = ZSCORE(RANK((vwap - c) / (c + 1e-9)))

    # 2. Overnight: Multiplicative interaction of gap and relative volume
    # Filters microstructure noise by weighting gap conviction
    gap = (o / c.shift(1)) - 1.0
    rel_vol = val / TS_MEAN(val, 60).replace(0.0, np.nan)
    overnight_gap = RANK(gap) * RANK(rel_vol)

    # 3. Path Quality: Distance to 252-day high
    # Replaces redundant 60-day momentum to reduce style correlation
    high_252 = TS_MAX(h, 252)
    path_quality = RANK((c - high_252) / (high_252 + 1e-9))

    # 4. Volatility regime: Parkinson range dampener
    # Captures intraday volatility friction
    parkinson = (np.log(h / l + 1e-9)**2) / (4.0 * np.log(2.0))
    vol_regime = RANK(EMA(parkinson, 20))

    # 5. Composite signal construction
    # Additive combination with a macro-conditioning gate
    raw_signal = path_quality + vwap_pressure + overnight_gap - 0.5 * vol_regime

    # 6. Macro-conditioning: Multiply by sign of FX trend
    # Normalizes performance across USDRUB regimes
    fx_trend = np.sign(usdrub.pct_change(20))
    conditioned_signal = raw_signal * fx_trend

    # 7. Final Factor Stability: Smoothed and clipped ZSCORE
    # DECAYLINEAR(15) manages turnover while capping controls extreme outliers
    final_factor = DECAYLINEAR(ZSCORE(conditioned_signal).clip(-3.0, 3.0), 15)
    
    return final_factor