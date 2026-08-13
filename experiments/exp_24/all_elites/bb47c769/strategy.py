from __future__ import annotations
import pandas as pd
from helper import RANK, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract inputs and unstack to wide format (begin x secid)
    c = panel['close'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    brent = panel['brent'].unstack('secid') # Aggregate macro context for regime scaling
    
    # Calculate microstructure pressure: close vs VWAP divergence
    # Institutional flow typically leads to persistent close-to-vwap spreads
    pressure = (c - v) / (v + 1e-9)
    
    # Normalize by turnover conviction to suppress low-volume noise
    # Using volume compared to 20-day mean identifies abnormal liquidity pressure
    vol_acc = vol / (TS_MEAN(vol, 20) + 1e-9)
    
    # Macro-conditioned tilt: scale by Brent price trend to adapt to energy cycles
    # Brent movement provides a signal for systemic risk preference in Russian equities
    brent_trend = (brent - brent.shift(10)) / (brent.shift(10) + 1e-9)
    
    # Combine into a composite signal and apply decay linear smoothing
    # DecayLinear improves information horizon by weighting recent data more heavily
    raw_signal = pressure * vol_acc * brent_trend
    smoothed_signal = DECAYLINEAR(raw_signal, 20)
    
    # Rank-transform for cross-sectional stability and to reduce signal intensity range
    # This mitigates the impact of outliers and improves RankIC stability
    return RANK(smoothed_signal)