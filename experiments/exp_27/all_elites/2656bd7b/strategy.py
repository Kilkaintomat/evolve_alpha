from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, TS_CORR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract primitives
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    close = panel['close'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    
    # 1. Volatility Scaling (Parkinson Range Volatility)
    # Normalizes price moves by intraday dispersion to filter out noisy regimes
    parkinson_vol = (np.log(high / low + 1e-9)**2) / (4 * np.log(2))
    vol_adj = parkinson_vol.rolling(20).mean().pow(0.5) + 1e-6
    
    # 2. Institutional Flow Intensity
    # Dynamically estimate significance of price moves using volume-price correlation
    ret = (close / open_p) - 1
    flow_intensity = TS_CORR(ret, volume, 15)
    
    # 3. Microstructure Shadow Ratio
    # Captured as the imbalance between buying vs selling pressure within the bar
    range_ = (high - low + 1e-9)
    upper_wick = (high - np.maximum(open_p, close)) / range_
    lower_wick = (np.minimum(open_p, close) - low) / range_
    shadow_pressure = upper_wick - lower_wick
    
    # 4. Composite Signal
    # Weight the shadow pressure by dynamic correlation intensity and normalize by volatility
    raw_signal = (shadow_pressure * flow_intensity) / vol_adj
    
    # 5. Adaptive Smoothing
    # 15-bar DECAYLINEAR reduces lag and turnover while capturing microstructure decay
    smoothed = DECAYLINEAR(raw_signal, 15)
    
    # 6. Cross-sectional Ranking
    # Standardize the signal to ensure it conforms to the beta-neutral book constraints
    return ZSCORE(RANK(smoothed))