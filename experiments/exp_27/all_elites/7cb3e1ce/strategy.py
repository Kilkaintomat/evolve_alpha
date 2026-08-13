from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, ZSCORE, CORR, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Microstructure Exhaustion: VWAP deviation signal
    # Measures institutional execution pressure over a 20-bar horizon
    vwap_pressure = (c - vwap) / (c + 1e-9)

    # 2. Institutional Conviction: Return-Volume correlation
    # Captures trend quality supported by liquidity flow (20-bar window)
    flow_conviction = CORR(ret, v, 20)

    # 3. Overnight Risk Premia: Intraday gap reflection
    # Differentiates overnight news reaction from pure noise
    gap = (o / c.shift(1)) - 1.0

    # 4. Composite Alpha generation
    # Multiplicative interaction ensures signal is only high when all indicators align
    # Gated by flow_conviction to ensure momentum is liquidity-backed
    raw_signal = (vwap_pressure + gap) * flow_conviction

    # 5. Temporal Smoothing
    # Responsive 20-bar decay reduces churn while maintaining directional edge
    smoothed = DECAYLINEAR(raw_signal, 20)

    # 6. Final cross-sectional rank for stable beta-neutral projection
    # RANK ensures signal is robust to extreme outliers
    return RANK(smoothed)