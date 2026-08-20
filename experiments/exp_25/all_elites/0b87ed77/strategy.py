from __future__ import annotations
import pandas as pd
import numpy as np
from helper import SHIFT, DECAYLINEAR, RANK, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data fields for cross-sectional processing
    # c: close, o: open, h: high, l: low, v: turnover, fx: USDRUB
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['turnover'].unstack('secid')
    fx = panel['usdrub'].unstack('secid')

    # 1. Overnight gap vs intraday return interaction as a reversal mechanism
    # Captured as (Open_t - Close_t-1) / Close_t-1
    gap = (o - SHIFT(c, 1)) / SHIFT(c, 1)
    intraday = (c - o) / o
    # Interaction: mean-reversion of gap through intraday reversal
    signal_base = -1 * gap * intraday

    # 2. Macro-conditioned tilt: scale the signal by the recent USDRUB trend
    # This captures regime-dependent alpha
    fx_trend = (fx - SHIFT(fx, 20)) / SHIFT(fx, 20)
    signal_macro = signal_base * fx_trend

    # 3. Microstructure liquidity-scaled volatility (as a risk-management filter)
    # Range-based volatility (Parkinson) to replace simple price variance
    range_vol = ((h - l) / c)**2
    micro_vol = DECAYLINEAR(range_vol * v, 150)

    # Final signal construction: macro-weighted trend / liquidity-vol risk
    combined = signal_macro / (micro_vol + 1e-9)

    # 4. Smoothing: EMA(factor, 20) slows rank churn
    # Turnover reduction increases net pnl by minimizing execution costs
    smoothed = EMA(combined, 20)

    # Return RANK for cross-sectional robustness
    return RANK(smoothed)