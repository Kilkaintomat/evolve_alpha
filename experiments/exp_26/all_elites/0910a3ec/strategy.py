from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, RANK, TS_SUM, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data into wide format for cross-sectional operations
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Microstructure pressure: Divergence from VWAP
    # We use a 5-day responsive window for volatility normalization to adapt to regime shifts
    log_range_sq = (np.log(h / (l + 1e-9)))**2
    parkinson_vol_5d = log_range_sq.rolling(5).sum() / (4 * 5 * np.log(2))
    # Normalize pressure to identify mean-reversion opportunities
    rel_pressure = (c - vwap) / (c * (np.sqrt(parkinson_vol_5d) + 1e-9))

    # 2. Abnormal volume: Identify liquidity shocks relative to 60-day mean
    # This captures the conviction behind the price pressure signal
    avg_vol = TS_SUM(vol, 60) / 60
    abnormal_vol = vol / (avg_vol + 1e-9)

    # 3. Liquidity-weighted momentum: 10-day window to capture information diffusion
    # Normalizing with volume to isolate informed directional movement
    vw_ret = EMA(ret * vol, 10) / (EMA(vol, 10) + 1e-9)

    # 4. Cross-sectional ranking to minimize influence of extreme outliers
    # Using rank ensures the signal remains bounded and robust across market regimes
    rank_pressure = RANK(-rel_pressure)
    rank_vw_ret = RANK(vw_ret * abnormal_vol)

    # 5. Combined alpha mechanism: Summing two distinct, weakly correlated sources of alpha
    raw_factor = rank_pressure + rank_vw_ret

    # 6. Apply final smoothing via DECAYLINEAR to increase signal persistence
    # A 40-bar window significantly reduces signal turnover to meet fitness regularizer constraints
    return DECAYLINEAR(raw_factor, 40)