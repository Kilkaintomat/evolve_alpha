from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, EMA, TS_MAX, TS_MIN, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    ret_abs = panel['ret'].unstack('secid').abs()
    shifted_c = c.shift(1)

    # 1. Trend component: Relative position in 30-day range
    # Higher values indicate positive momentum within the recent trading band
    rng = (TS_MAX(h, 30) - TS_MIN(l, 30)).replace(0.0, np.nan)
    trend_pos = (c - TS_MIN(l, 30)) / rng

    # 2. Microstructure: Close to VWAP pressure
    # Captures mean-reversion pressure relative to daily volume execution
    pressure = c / vwap.replace(0.0, np.nan)

    # 3. Overnight Gap Component: Capture open/close inefficiency
    # Reflects overnight news/sentiment impact on opening prices
    gap = (o / shifted_c) - 1.0

    # 4. Liquidity-Beta adaptation: Amihud-inspired weight to filter noise
    # Reduces signal exposure for illiquid names that move on low volume
    amihud = ret_abs / (turnover.replace(0.0, np.nan) + 1e-9)
    liq_weight = 1.0 - RANK(amihud)

    # 5. Composite raw signal assembly
    # Combine trend, pressure, and gap signals, weighted by liquidity
    raw_signal = (RANK(trend_pos) - RANK(pressure) + RANK(gap)) * liq_weight

    # 6. Non-linear sharpening to emphasize tail behavior
    # SIGNEDPOWER(1.5) increases sensitivity to extreme cross-sectional outliers
    sharpened = SIGNEDPOWER(raw_signal, 1.5)

    # 7. Smoothing: DECAYLINEAR(10) for improved signal recency
    # Lower decay window (10) vs original (20) targets faster information diffusion
    return ZSCORE(DECAYLINEAR(sharpened, 10))