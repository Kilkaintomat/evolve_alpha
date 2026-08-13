from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, ZSCORE, TS_SUM, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data for cross-sectional operations
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Microstructure pressure: (close-vwap) divergence to identify short-term mean reversion
    # Captured as price deviation from volume-weighted fair value over 1d
    pressure = (c - vwap) / (c + 1e-9)

    # 2. Abnormal volume: identify liquidity shocks relative to 60d mean
    # This helps weight the importance of price-pressure signal by volume conviction
    avg_vol = TS_SUM(vol, 60) / 60
    abnormal_vol = vol / (avg_vol + 1e-9)

    # 3. Volume-weighted return trend: use 40d window to capture medium-term direction
    # Normalizing with volume to capture informed trading direction
    # The span 40 provides a balance between reactivity and turnover reduction
    vw_ret = EMA(ret * vol, 40) / (EMA(vol, 40) + 1e-9)

    # 4. Cross-sectional normalization: transform components to Z-scores
    # This forces components onto a shared scale for consistent combination
    z_pressure = ZSCORE(pressure)
    z_vw_ret = ZSCORE(vw_ret * abnormal_vol)

    # 5. Combined alpha mechanism: blend mean-reversion (pressure) and momentum (trend)
    # Subtracting pressure identifies overextended prices (reversion)
    # Adding trend captures momentum in liquid names
    factor = -z_pressure + z_vw_ret

    # 6. Final smoothing (EMA 20) to reduce signal churn/turnover penalty
    # This ensures the final signal is robust for the portfolio construction harness
    return EMA(factor, 20)