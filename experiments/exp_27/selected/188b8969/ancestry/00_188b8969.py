from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, ZSCORE, CORR, TS_MEAN, TS_STD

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
    # Normalize volume by its 60-day mean to capture liquidity shocks
    vol_norm = v / (TS_MEAN(v, 60) + 1e-9)
    flow_conviction = CORR(ret, vol_norm, 20)

    # 3. Overnight Risk Premia: Intraday gap reflection
    # Differentiates overnight news reaction from pure noise
    gap = (o / c_prev.clip(lower=1e-6)) - 1.0

    # 4. Composite Alpha generation
    # Added Amihud-style liquidity filter (inverse turnover) to exclude erratic volume names
    liquidity_filter = 1.0 / (turnover + 1e-9)
    raw_signal = (vwap_pressure + gap) * flow_conviction * RANK(liquidity_filter)

    # 5. Risk-Managed Scaling
    # Normalize by trailing 60-bar volatility to suppress signal during high-volatility regimes
    vola_scale = TS_STD(ret, 60) + 1e-9
    scaled_signal = raw_signal / vola_scale

    # 6. Temporal Smoothing
    # Maintain 60-day decay to keep turnover stable for the beta-neutral book
    smoothed = DECAYLINEAR(scaled_signal, 60)

    # 7. Final cross-sectional rank for stable beta-neutral projection
    return ZSCORE(RANK(smoothed))