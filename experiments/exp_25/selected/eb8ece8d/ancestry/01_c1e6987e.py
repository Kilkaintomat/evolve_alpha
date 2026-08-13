from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_MEAN, DECAYLINEAR, EMA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core data for cross-sectional operations
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Microstructure: Price-VWAP divergence (pressure vs value)
    # Normalizing with (c+1e-9) to avoid division by zero.
    price_pressure = (c - vwap) / (c + 1e-9)

    # 2. Abnormal Volume: Liquidity-flow anomaly
    # Use 20-bar mean to capture faster microstructural shifts
    avg_vol = TS_MEAN(v, 20)
    abnormal_vol = v / (avg_vol + 1e-9)

    # 3. Volatility Adjustment: Parkinson range volatility
    # Divide by range volatility to prioritize low-volatility regimes
    range_vol = ((h - l) / (c + 1e-9)).rolling(window=22).std()
    
    # 4. Additive Alpha Synthesis: Combining rank-normalized signals 
    # Applying volatility filter to the sum of pressure and abnormal volume
    alpha_raw = RANK(price_pressure) + RANK(abnormal_vol)
    alpha_vol_adj = alpha_raw / (range_vol + 1e-9)

    # 5. Smoothing: Persistence enforcement
    # Reduced smoothing to 40 bars to balance turnover and signal freshness
    smoothed_alpha = DECAYLINEAR(EMA(alpha_vol_adj, 20), 40)

    # 6. Final Ranking: Cross-sectional projection for book selection
    return RANK(smoothed_alpha)