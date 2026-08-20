from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, CORR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and volume data from panel
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: VWAP-Price divergence
    # Measures institutional execution pressure; normalized by vwap
    vwap_div = (c - vwap) / (vwap + 1e-9)

    # 2. Intraday vs Overnight: Gap behavior normalized by Parkinson-style range
    # Measures overnight risk-taking vs daytime exhaustion
    daily_range = (h - l).replace(0, 1e-9)
    overnight_gap = (o / c.shift(1) - 1) / daily_range

    # 3. Macro-Conditioned Tilt
    # Captures sensitivity to FX regimes; multiply by FX trend to adjust signal exposure
    asset_fx_corr = CORR(ret, usdrub, 60)
    fx_trend = (usdrub / usdrub.shift(20) - 1)
    macro_tilt = asset_fx_corr * fx_trend

    # 4. Composite signal generation
    # Microstructure inputs combined with liquidity-adjusted macro tilts
    raw_signal = (vwap_div + overnight_gap) * (1 + macro_tilt)

    # 5. Temporal Smoothing: 40-bar DECAYLINEAR to reduce churn
    # Longer memory window lowers turnover penalty while preserving directional conviction
    smoothed = DECAYLINEAR(raw_signal, 40)

    # 6. Final cross-sectional normalization
    # Standardizing for the beta-neutral projection engine
    return ZSCORE(RANK(smoothed))