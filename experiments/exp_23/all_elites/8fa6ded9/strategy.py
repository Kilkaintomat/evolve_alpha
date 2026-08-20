from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, SHIFT, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing, volume, and macro data
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    usd = panel['usdrub'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # Calculate directional count trend as in Parent 2
    # Using a 40-day window to reduce redundancy compared to 60-day
    up = (c > SHIFT(c, 1)).astype(float)
    dn = (c < SHIFT(c, 1)).astype(float)
    direction = TS_MEAN(up, 40) - TS_MEAN(dn, 40)

    # Calculate relative turnover to weight liquid price trends
    v_rel = v / TS_MEAN(v, 40)
    
    # Calculate macro regime strength using USDRUB trend
    # Normalizing trend by absolute move to capture directional conviction
    usd_delta = (usd - SHIFT(usd, 20)) / SHIFT(usd, 20)
    
    # Combine direction with liquidity flow and macro context
    signal = direction * v_rel * usd_delta

    # Apply volatility scaling to dampen signal in high-risk regimes
    # Using 20-day rolling return standard deviation
    vol_scale = TS_STD(ret, 20)
    
    # Ensure stable division by adding a small epsilon
    return signal / (vol_scale + 1e-6)