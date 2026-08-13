from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, ZSCORE, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    close = panel['close'].unstack('secid')
    open_price = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    
    # 1. Microstructure pressure: Close vs VWAP divergence
    # Measures intraday price pressure, indicating potential mean reversion
    pressure = (close - vwap) / (close + 1e-9)
    
    # 2. Overnight gap component: (Open_t / Close_t-1) - 1
    # Captures overnight information flow, normalized via ZSCORE to prevent dominance
    gap = ZSCORE((open_price / SHIFT(close, 1)) - 1)
    
    # 3. Composite logic: Combining gap with intraday price pressure
    # Longer EMA windows (40 and 60) are used to satisfy turnover_reg constraints
    # and improve factor_autocorr_raw towards the 0.9 target.
    raw_signal = (gap * EMA(volume, 40)) - EMA(pressure, 60)
    
    # 4. Final normalization: ZSCORE ensures stationarity for B2 projection
    # Smoothing the final output reduces high-frequency noise sensitivity
    return ZSCORE(EMA(raw_signal, 40))