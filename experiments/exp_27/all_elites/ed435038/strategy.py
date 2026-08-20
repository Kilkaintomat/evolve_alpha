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
    value = panel['value'].unstack('secid')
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
    # Use SIGNEDPOWER to amplify conviction tails and improve signal separation
    raw_signal = (vwap_pressure + gap) * SIGNEDPOWER(flow_conviction, 2)

    # 5. Liquidity Impact Filter: Use Amihud-style friction measure (abs_ret/value)
    # This filters out low-friction names that might introduce noise in the beta-net book
    amihud_impact = (ret.abs() / (value + 1e-9)).rolling(20).mean()
    liquidity_filter = RANK(amihud_impact)

    # 6. Risk-Managed Scaling
    # Normalize by trailing 60-bar volatility to suppress signal during vol-shocks
    vola_scale = TS_STD(ret, 60) + 1e-9
    scaled_signal = raw_signal * liquidity_filter / vola_scale

    # 7. Temporal Smoothing: Reduce window to 30 to lower turnover and lag
    # This balances response time with the turnover_optimization constraint
    smoothed = DECAYLINEAR(scaled_signal, 30)

    # 8. Final cross-sectional rank for stable beta-neutral projection
    return RANK(smoothed)