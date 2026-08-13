from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, DECAYLINEAR, RANK, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract basic market data
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['turnover'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # Parkinson range volatility: log(h/l)^2 normalized over 20 days to reduce noise
    # Using 20-bar DECAYLINEAR to stay more responsive than the 60-bar EMA previously used
    parkinson_vol = (np.log(h / (l + 1e-9)) ** 2) / (4 * np.log(2))
    vol_smooth = DECAYLINEAR(parkinson_vol, 20)

    # Liquidity friction proxy: Amihud-like magnitude (abs(ret)/turnover)
    # ZSCORE individual components to prevent extreme outliers from skewing the signal
    amihud_proxy = DECAYLINEAR(ZSCORE(abs(ret) / (v + 1e-9)), 20)

    # Abnormal volume: current volume relative to 60-bar mean
    # This filters for stocks where liquidity shocks are currently happening
    avg_vol = TS_MEAN(v, 60)
    abn_vol = ZSCORE(v / (avg_vol + 1e-9))

    # Liquidity-risk premium signal: higher friction stocks at higher vol are 'riskier'
    # Combining smoothed components to capture the liquidity risk premium
    raw_signal = (amihud_proxy / (vol_smooth + 1e-9)) * abn_vol

    # Use RANK to ensure cross-sectional robustness.
    # Final ranking helps with the 10-stock long-only constraint.
    return RANK(raw_signal)