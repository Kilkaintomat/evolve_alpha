from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, ZSCORE, CORR, TS_MEAN, TS_STD, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    c_prev = c.shift(1)

    # 1. Microstructure Exhaustion: VWAP deviation signal
    # Measures institutional execution pressure over a 20-bar horizon
    vwap_pressure = (c - vwap) / (c + 1e-9)

    # 2. Institutional Conviction: Vol-shock adjusted flow conviction
    # Normalized volume by its 60-day mean to capture liquidity shocks
    vol_norm = v / (TS_MEAN(v, 60) + 1e-9)
    # Amplify conviction tails with SIGNEDPOWER to improve cross-sectional discrimination
    flow_conviction = SIGNEDPOWER(CORR(ret, vol_norm, 20), 0.5)

    # 3. Overnight Risk Premia: Intraday gap reflection
    # Differentiates overnight news reaction from pure noise
    gap = (o / c_prev.clip(lower=1e-6)) - 1.0

    # 4. Composite Alpha generation
    # Liquidity filter using inverse turnover to exclude erratic volume names
    liquidity_filter = 1.0 / (turnover + 1e-9)
    raw_signal = (vwap_pressure + gap) * flow_conviction * RANK(liquidity_filter)

    # 5. Volatility-Regime Scaling
    # Use ratio of 20-bar vs 60-bar vol to dampen signals during vol-shocks
    vola_ratio = (TS_STD(ret, 20) + 1e-9) / (TS_STD(ret, 60) + 1e-9)
    scaled_signal = raw_signal / (vola_ratio + 1e-9)

    # 6. Temporal Smoothing
    # Lowered decay to 30 days to increase responsiveness for microstructure alpha
    smoothed = DECAYLINEAR(scaled_signal, 30)

    # 7. Final cross-sectional rank for stable beta-neutral projection
    # RANK ensures signal is robust to extreme outliers and standardizes intensity
    return ZSCORE(RANK(smoothed))