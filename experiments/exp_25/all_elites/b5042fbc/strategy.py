from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, RANK, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract basic market data
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['turnover'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # Parkinson range volatility: log(h/l)^2 normalized over 60 days to reduce noise
    # Parkinson provides a more robust estimate of true daily vol than close-to-close returns
    parkinson_vol = (np.log(h / l) ** 2) / (4 * np.log(2))
    vol_smooth = EMA(parkinson_vol, 60)

    # Liquidity friction proxy: Amihud-like magnitude (abs(ret)/turnover)
    # We use 60-bar EMA to improve stability and force lower rank churn
    amihud_proxy = EMA(abs(ret) / (v + 1e-9), 60)

    # Abnormal volume: current volume relative to 60-bar mean
    # This filters for stocks where liquidity shocks are currently happening
    avg_vol = TS_MEAN(v, 60)
    abn_vol = v / (avg_vol + 1e-9)

    # Liquidity-risk premium signal: higher friction stocks at higher vol are 'riskier'
    # Multiplying by abnormal volume captures active liquidity shocks
    raw_signal = (amihud_proxy / (vol_smooth + 1e-9)) * abn_vol

    # Use RANK to ensure cross-sectional robustness and limit outlier impact
    # This produces a stable ranking compatible with the 10-stock long-only harness
    return RANK(raw_signal)