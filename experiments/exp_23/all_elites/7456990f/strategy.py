from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    c_prev = SHIFT(c, 1)

    # 1. Parkinson range volatility (microstructure proxy)
    # Uses range (H/L) instead of returns to capture intraday dispersion
    pk_vol = (np.log(h / (l + 1e-9))) ** 2
    roll_pk_vol = TS_MEAN(pk_vol, 20)

    # 2. Volume-interaction ratio
    # Normalizes trade volume by 20-day mean to isolate abnormal activity
    vol_ratio = v / (TS_MEAN(v, 20) + 1e-9)

    # 3. Overnight gap capture
    # Captures drift between close of t-1 and open of t
    gap = (o - c_prev) / (c_prev + 1e-9)

    # Compose alpha: Liquidity-volatility interplay adjusted by overnight drift
    # Parkinson vol provides a cleaner volatility regime than return-based TS_STD
    signal = (vol_ratio * gap) / (roll_pk_vol + 1e-9)

    # 4. Smoothing for turnover control
    # 25-day decay window balances responsiveness and signal persistence
    smoothed = DECAYLINEAR(signal, 25)

    # Final cross-sectional ranking
    return RANK(smoothed)