from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, RANK, TS_SUM, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data for calculation
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    c_lag = c.shift(1)

    # 1. Microstructure pressure: Close-VWAP divergence (mean-reversion)
    # Use RANK to keep the distribution stable and reduce outlier sensitivity
    pressure = RANK((c - vwap) / (c + 1e-9))

    # 2. Overnight Gap Return: (Open_t / Close_t-1) - 1
    # Adds a source of alpha uncorrelated with intraday microstructure
    gap = RANK((o / (c_lag + 1e-9)) - 1)

    # 3. Abnormal volume: identify liquidity shocks relative to 60d mean
    # Smoothed volume flow acts as a proxy for trend conviction
    avg_vol = TS_SUM(vol, 60) / 60
    abnormal_vol = vol / (avg_vol + 1e-9)

    # 4. Volume-weighted return trend
    # Focus on 40d EMA to capture structural direction
    vw_ret = EMA(ret * vol, 40) / (EMA(vol, 40) + 1e-9)
    z_vw_ret = RANK(vw_ret * abnormal_vol)

    # 5. Combined alpha mechanism
    # Blending mean-reversion, gap, and momentum components
    # Using rank-normalized inputs to prevent signal dominance by single features
    factor = -pressure + gap + z_vw_ret

    # 6. Final smoothing (EMA 60) to reduce signal churn/turnover penalty
    # Increased window to dampen high turnover observed in historical runs
    return EMA(factor, 60)