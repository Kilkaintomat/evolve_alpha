from __future__ import annotations
import pandas as pd
import numpy as np
from helper import TS_MEAN, SLOPE_T, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives to memory-efficient wide format
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')

    # 1. Momentum component: Retain the proven performance of the GTJA #147 slope
    # Preserves the core alpha mechanism while reducing weight relative to new signal
    momentum = SLOPE_T(TS_MEAN(c, 12), 12)

    # 2. Microstructure component: VWAP-based price pressure
    # Captures intraday friction/mean-reversion missed by daily momentum
    price_pressure = (vwap - c) / (c + 1e-9)

    # 3. Volatility normalization: Parkinson range as a cleaner volatility proxy than std
    # Adjusts signal magnitude to favor stable, high-conviction trends
    parkinson = np.square(np.log((h + 1e-9) / (l + 1e-9))) / (4 * np.log(2) + 1e-9)
    vol_adj = 1.0 / (EMA(parkinson, 20) + 1e-9)

    # 4. Composite signal generation
    # Combine momentum with microstructure friction, filtered by inverse volatility
    # Weights are chosen to balance the proven momentum signal with the new friction alpha
    composite = (0.6 * momentum) + (0.4 * price_pressure * vol_adj)

    # 5. Cross-sectional normalization
    # Returns standardized rankings for stable book execution
    return ZSCORE(composite)