from __future__ import annotations
import pandas as pd
import numpy as np
from helper import TS_MEAN, REGBETA, RANK, SCALE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Corwin-Schultz spread estimator (daily proxy)
    # Uses the ratio of high/low prices to identify microstructure noise
    log_hl = (np.log(high) - np.log(low))**2
    spread = TS_MEAN(log_hl, 2).clip(0, 1) # Rolling 2-day smoothing

    # 2. Abnormal volume mechanism
    # Identifies stocks with significant volume deviations from 60-day norm
    avg_vol = TS_MEAN(vol, 60) + 1e-6
    abnormal_vol = vol / avg_vol

    # 3. Combine microstructure spread and volume pressure
    # We focus on high-spread, high-volume names as they encode liquidity risk premiums
    raw_signal = SCALE(spread) * SCALE(abnormal_vol)

    # 4. Beta-residualization to ensure alpha is idiosyncratic
    # This removes market beta from the raw signal before the final cross-sectional rank
    beta = REGBETA(raw_signal, mkt, 252)
    alpha = raw_signal - beta.shift(1) * mkt

    # Return the ranked alpha
    return RANK(alpha)