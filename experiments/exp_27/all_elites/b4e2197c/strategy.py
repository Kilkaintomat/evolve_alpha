from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, CORR, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack necessary fields for a volume-price flow mechanism
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Price-VWAP deviation: Measures intraday pressure/imbalance
    # Using 20-bar decay to smooth out microstructure noise
    price_pressure = DECAYLINEAR(close - vwap, 20)
    
    # 2. Flow proxy: Vol-Return correlation to identify institutional trend participation
    # Smoothed to prevent rapid position flipping
    flow_signal = CORR(ret, vol, 20)
    
    # 3. Composite construction: Interaction of pressure and flow
    # Logic: High volume-price correlation combined with pressure deviation acts as a signal
    raw_alpha = price_pressure * flow_signal
    
    # 4. Smoothing: EMA applied to raw output to further lower turnover (autocorr improvement)
    # 10-bar EMA provides a balance between persistence and responsiveness
    smoothed_alpha = EMA(raw_alpha, span=10)
    
    # 5. Normalization: Cross-sectional ZSCORE ensures the signal is centered for beta-neutral projection
    # This prevents extreme values from dominating the book's weight allocation
    return ZSCORE(smoothed_alpha)