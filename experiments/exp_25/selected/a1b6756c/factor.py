from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, TS_STD, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Use High/Low for Parkinson volatility (proxy for intraday range volatility)
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    # Parkinson range volatility: log(h/l)^2 normalized over 20 days
    parkinson_vol = (np.log(h / l) ** 2) / (4 * np.log(2))
    vol_smooth = parkinson_vol.rolling(window=20).mean()
    
    # Use Turnover for liquidity friction proxy
    turnover = panel['turnover'].unstack('secid')
    # Amihud-like proxy: daily return magnitude / trading value
    # We use volume/turnover to capture liquidity-based persistence
    ret = panel['ret'].unstack('secid')
    amihud_proxy = abs(ret) / (turnover + 1e-9)
    
    # Combine microstructure signal: liquidity shock normalized by volatility
    # This captures the 'liquidity risk premium' rather than momentum
    micro_signal = amihud_proxy / (vol_smooth + 1e-9)
    
    # Cross-sectional ZSCORE to stabilize the ranking and reduce outliers
    # This ensures the factor is robust across the 50-name cross-section
    return ZSCORE(micro_signal)