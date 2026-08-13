from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, RANK, TS_STD, TS_SUM

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core price and volume data
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')

    # 1. Microstructure: VWAP-Close divergence, normalized by adaptive Parkinson range vol
    # Using a shorter 10-day window for responsiveness to microstructure shifts
    log_range = np.log(h / (l + 1e-9))
    parkinson_vol = (log_range**2).rolling(10).mean().pow(0.5)
    vwap_pressure = -(c - vw) / (c * (parkinson_vol + 1e-9))

    # 2. Momentum: Volume-weighted return trend
    # Captures institutional accumulation/distribution patterns
    vw_trend = EMA(ret * vol, 40) / (EMA(vol, 40) + 1e-9)

    # 3. Liquidity: Relative abnormal volume to identify liquidity shocks
    # Measures trading conviction relative to a 60-bar historical baseline
    avg_vol = TS_SUM(vol, 60) / 60
    abnormal_vol = vol / (avg_vol + 1e-9)

    # 4. Ensembling components via ranking to ensure balanced contribution
    # Prevents any single high-variance leg from dominating the factor
    rank1 = RANK(vwap_pressure)
    rank2 = RANK(vw_trend * abnormal_vol)

    # 5. Combined alpha with aggressive smoothing
    # EMA(60) reduces churn and stabilizes the ranking over time
    raw_factor = rank1 + rank2
    return EMA(raw_factor, 60)