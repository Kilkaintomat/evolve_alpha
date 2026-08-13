from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_STD, EMA, TS_MAX, TS_MIN, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and volume data from panel
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-regime filter: compute beta to USDRUB to detect sensitivity
    # We use a 21-day window to align with standard trading month periodicity
    beta_fx = REGBETA(ret, usdrub.pct_change(1), 21)

    # 2. Normalize price within 21-day range for mean-reversion
    hl_range = TS_MAX(h, 21) - TS_MIN(lo, 21)
    oscillator = (c - TS_MIN(lo, 21)) / (hl_range + 1e-8)

    # 3. Microstructure gap sensitivity with rank-based volume normalization
    # Use rank to make the liquidity measure resistant to extreme daily outliers
    v_rank = RANK(v / v.rolling(21, min_periods=10).mean())
    gap = (c - o) / (o + 1e-8)

    # 4. Combine components: oscillate, gap, and volume-context
    # We add the macro-beta to bias the selection toward names with FX-hedging characteristics
    signal = (oscillator + gap + beta_fx) * v_rank

    # 5. Volatility-scaling to control for risk-adjusted performance
    # 21-day volatility matches the oscillation lookback window
    vol = TS_STD(ret, 21)
    scaled_signal = signal / (vol + 1e-8)

    # 6. Apply decay-based smoothing to output signal
    # EMA with 10-day span provides balance between responsiveness and excessive turnover
    return EMA(scaled_signal, 10)