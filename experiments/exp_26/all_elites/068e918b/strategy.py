from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, SIGNEDPOWER

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core primitives for processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    close_prev = close.shift(1)
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Trend Momentum: 60d decay window for institutional persistence
    # Using volume conviction to scale the trend returns
    vol_conv = vol / (TS_MEAN(vol, 60) + 1e-9)
    trend = DECAYLINEAR(ret * vol_conv, 60)

    # 2. Overnight Gap Signal: Captures microstructure alpha
    # Often distinct from daytime price momentum
    overnight_gap = (open_p / close_prev) - 1.0

    # 3. Non-linear Liquidity Gate: Capture unexpected liquidity shocks
    # Amihud shock normalized and transformed by SIGNEDPOWER
    amihud = ret.abs() / (turnover + 1e-9)
    amihud_shock = SIGNEDPOWER(amihud / (TS_MEAN(amihud, 60) + 1e-9), 1.0)
    liquidity_gate = 1.0 - RANK(amihud_shock)

    # 4. Signal Synthesis: Focused hierarchy
    # Combining momentum, overnight information, and liquidity quality
    raw_signal = (0.4 * ZSCORE(trend) + 0.3 * ZSCORE(overnight_gap) + 0.3 * ZSCORE(liquidity_gate))

    # 5. Smoothing: 25-day EMA strikes balance between turnover and persistence
    # Reduces lag compared to 60d, but prevents the churn of 10d smoothing
    smoothed = EMA(raw_signal, 25)

    # Output rank ensures cross-sectional, beta-neutral alignment
    return RANK(smoothed)