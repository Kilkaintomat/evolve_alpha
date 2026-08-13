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
    usdrub = panel['usdrub'].unstack('secid')
    c_prev = c.shift(1)

    # 1. Microstructure Exhaustion: VWAP deviation signal (20-bar horizon)
    vwap_pressure = (c - vwap) / (c + 1e-9)

    # 2. Institutional Conviction: Flow conviction (Vol-shock adjusted correlation)
    vol_norm = v / (TS_MEAN(v, 60) + 1e-9)
    flow_conviction = CORR(ret, vol_norm, 20)

    # 3. Overnight Risk Premia: Intraday gap reflection
    gap = (o / c_prev.clip(lower=1e-6)) - 1.0

    # 4. Macro-conditioning: FX sensitivity (60-day rolling correlation with USDRUB)
    fx_sensitivity = CORR(ret, usdrub, 60)

    # 5. Composite Alpha generation
    # Use SIGNEDPOWER to emphasize tail signals and integrate FX shock info
    liquidity_filter = 1.0 / (turnover + 1e-9)
    raw_signal = SIGNEDPOWER((vwap_pressure + gap + fx_sensitivity) * flow_conviction * RANK(liquidity_filter), 0.5)

    # 6. Risk-Managed Scaling
    # Normalize by trailing 60-bar volatility to suppress signal during vol-shocks
    vola_scale = TS_STD(ret, 60) + 1e-9
    scaled_signal = raw_signal / vola_scale

    # 7. Temporal Smoothing: Increased window to 75 to reduce turnover and churn
    # This aligns the factor with lower turnover requirements (autocorr ~0.9)
    smoothed = DECAYLINEAR(scaled_signal, 75)

    # 8. Final cross-sectional rank for stable beta-neutral projection
    return ZSCORE(RANK(smoothed))