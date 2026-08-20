from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN, TS_STD, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    r = panel['ret'].unstack('secid')
    c_prev = SHIFT(c, 1)

    # 1. Path-quality filter (TS_MEAN/TS_STD)
    # Provides a risk-adjusted return score to prioritize reliable performers
    # Use 60 bars to balance stability and recency
    ret_mean = TS_MEAN(r, 60)
    ret_std = TS_STD(r, 60) + 1e-9
    path_quality = ret_mean / ret_std

    # 2. Parkinson range volatility (microstructure proxy)
    # Shortened to 10 bars to improve responsiveness
    pk_vol = (np.log(h / (l + 1e-9))) ** 2
    roll_pk_vol = TS_MEAN(pk_vol, 10)

    # 3. Volume-interaction ratio
    # Shortened to 10 bars for faster signal adaptation
    vol_ratio = v / (TS_MEAN(v, 10) + 1e-9)

    # 4. Overnight gap capture
    # Captures drift between close of t-1 and open of t
    gap = (o - c_prev) / (c_prev + 1e-9)

    # Compose alpha: Liquidity-volatility interaction scaled by path quality
    # This hybridizes gap-drift, vol-pressure, and risk-adjusted trend consistency
    signal = (vol_ratio * gap * path_quality) / (roll_pk_vol + 1e-9)

    # 5. Smoothing for turnover control
    # Extended to 60-bar decay to reduce noise and lower the turnover regularizer penalty
    smoothed = DECAYLINEAR(signal, 60)

    # Final cross-sectional ranking
    return RANK(smoothed)