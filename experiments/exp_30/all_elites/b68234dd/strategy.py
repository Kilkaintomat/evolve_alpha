from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract prices for microstructure analysis
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    
    # VWAP-Close divergence as a liquidity-pressure proxy
    # Divergence from VWAP suggests institutional execution pressure
    raw_pressure = (c / vw) - 1.0
    
    # Calculate Parkinson range volatility for signal scaling
    # This normalizes the pressure signal by intraday range, focusing on anomalies
    parkinson_vol = (h / l).apply(lambda x: x.rolling(20).apply(lambda w: (w.apply(lambda val: (val - 1)**2)).sum() / (4 * 0.693)))
    
    # Normalize pressure by relative volatility and volume trends
    # Identify abnormal liquidity events by comparing volume to 60-bar mean
    rel_vol = v / TS_MEAN(v, 60)
    scaled_signal = raw_pressure / (parkinson_vol + 1e-6) * rel_vol
    
    # Apply DECAYLINEAR to enforce signal persistence and reduce churn
    # A 30-bar decay window provides a stable information horizon
    smoothed_signal = DECAYLINEAR(scaled_signal, 30)
    
    # Return ZSCORE to provide a continuous cross-sectional ranking
    # This prevents binary thresholding and allows for fine-grained alpha signal
    return ZSCORE(smoothed_signal)