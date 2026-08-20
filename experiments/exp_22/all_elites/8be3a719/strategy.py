from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, SHIFT, ZSCORE, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking relevant data for cross-sectional operations
    adj_c = panel['adj_close'].unstack('secid')
    val = panel['value'].unstack('secid').replace(0, 1e-6)
    vol = panel['volume'].unstack('secid').replace(0, 1e-6)
    usdrub = panel['usdrub'].unstack('secid')

    # Calculate 20-day momentum, liquidity-weighted to account for execution constraints
    # Using 20-day window to reduce turnover relative to 10-day lookback
    mom = (adj_c - SHIFT(adj_c, 20)) / val

    # Log-transform volume to reduce the impact of discrete liquidity shocks
    # This creates a smoother volume-based liquidity trend
    norm_vol = np.log1p(vol) / EMA(np.log1p(vol), 20)

    # Calculate macro regime strength using 20-day USDRUB trend
    # This interaction helps capture performance differences across currency regimes
    macro_trend = (usdrub / SHIFT(usdrub, 20)) - 1

    # Combine momentum with volume dynamics and scale by macro trend
    # ZSCORE forces cross-sectional comparability
    factor = ZSCORE(mom * norm_vol * macro_trend)

    # Apply 20-day EMA smoothing to reduce signal churning
    # This addresses the high turnover penalty and improves the signal/noise ratio
    smoothed_factor = EMA(factor, 20)

    return smoothed_factor