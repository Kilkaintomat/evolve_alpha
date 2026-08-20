from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_MAX, TS_MIN, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core data extraction
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-regime filter: Use 21-day beta to FX
    # This provides a unique signal dimension with low style correlation
    beta_fx = REGBETA(ret, usdrub.pct_change(1), 21)

    # 2. Parkinson Volatility: Use High-Low range for more robust risk estimation
    # Replaces sensitive TS_STD to dampen noise in volatile regimes
    parkinson_vol = (np.log(h / lo) ** 2) / (4 * np.log(2))
    vol_smooth = EMA(parkinson_vol.rolling(21).mean(), 10) + 1e-8

    # 3. Liquidity weighting: Use 60-day relative turnover to match universe filter
    # 60-day window provides structural stability
    v_60 = v.rolling(60).median()
    v_rank = RANK(v / (v_60 + 1e-8))

    # 4. Price structure: Mean-reversion oscillator and gap signal
    hl_range = TS_MAX(h, 21) - TS_MIN(lo, 21)
    oscillator = (c - TS_MIN(lo, 21)) / (hl_range + 1e-8)
    gap = (c - o) / (o + 1e-8)

    # 5. Combined Signal with enhanced macro-beta influence
    # Weight beta_fx higher to exploit its unique informational content
    raw_signal = (0.3 * oscillator + 0.3 * gap + 0.4 * beta_fx) * v_rank

    # 6. Volatility-scaling and smoothing
    # Apply scaled signal with smoothing to keep turnover within budget
    scaled_signal = raw_signal / vol_smooth
    return EMA(scaled_signal, 15)