from __future__ import annotations
import pandas as pd
import numpy as np
from helper import SHIFT, REGBETA, DECAYLINEAR, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs to wide format for cross-sectional operations
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    pc = panel['close'].unstack('secid').shift(1) # Prev close for gap calc
    v = panel['volume'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Capture intraday VWAP-relative momentum drift
    # Using a 1e-12 stabilizer prevents division error
    vwap_drift = (c / (vwap + 1e-12)) - 1

    # 2. Capture overnight information diffusion (gap component)
    # Overnight gap captures overnight sentiment often omitted in pure intraday signals
    gap = (o / (pc + 1e-12)) - 1

    # 3. Combine drift and gap signals into a single raw alpha
    # Equal weighting as a starting point to capture both intraday and overnight drift
    raw_signal = vwap_drift + 0.5 * gap

    # 4. Adaptive smoothing with extended memory (252 bars)
    # DECAYLINEAR(..., 252) drastically reduces churn penalty in the fitness harness
    smoothed_signal = DECAYLINEAR(raw_signal, 252)

    # 5. Volatility normalization using Parkinson range to handle regime shifts
    # Parkinson range is less sensitive to intraday return noise than standard TS_STD
    range_vol = (h / (l + 1e-12)).rolling(20).mean()
    volatility_scaled = smoothed_signal / (range_vol + 1e-12)

    # 6. Beta-neutralization using 250-bar window for market-neutral stability
    # Subtracting market exposure ensures the factor captures stock-specific skill
    beta = REGBETA(ret, mkt, 250)
    residual_alpha = volatility_scaled - beta.shift(1) * mkt

    # 7. Final cross-sectional rank for orderly long-only book participation
    # Forces signal into a [-1, 1] range to prioritize top 50 liquid names
    return RANK(residual_alpha)