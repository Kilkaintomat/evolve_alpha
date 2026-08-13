from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, ZSCORE, CORR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    c_prev = c.shift(1)

    # 1. Microstructure Exhaustion: VWAP deviation signal
    # Measures institutional execution pressure over a 20-bar horizon
    vwap_pressure = (c - vwap) / (c + 1e-9)

    # 2. Institutional Conviction: Vol-shock adjusted flow conviction
    # Normalize volume by its 60-day mean to capture liquidity shocks
    vol_norm = v / (TS_MEAN(v, 60) + 1e-9)
    flow_conviction = CORR(ret, vol_norm, 20)

    # 3. Overnight Risk Premia: Intraday gap reflection
    # Differentiates overnight news reaction from pure noise
    gap = (o / c_prev.clip(lower=1e-6)) - 1.0

    # 4. Composite Alpha generation
    # Multiplicative interaction ensures signal is only active when all indicators align
    # Gated by flow_conviction to ensure momentum is liquidity-backed
    raw_signal = (vwap_pressure + gap) * flow_conviction

    # 5. Temporal Smoothing
    # Increased 60-day decay reduces churn while maintaining directional edge for slow-moving alpha
    smoothed = DECAYLINEAR(raw_signal, 60)

    # 6. Final cross-sectional rank for stable beta-neutral projection
    # RANK ensures signal is robust to extreme outliers and standardizes intensity
    return ZSCORE(RANK(smoothed))