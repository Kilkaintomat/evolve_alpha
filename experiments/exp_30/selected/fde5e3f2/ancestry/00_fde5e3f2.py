from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, DECAYLINEAR, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract volume, high, and low prices to construct liquidity and volatility indicators
    v = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    
    # Calculate volume-relative turnover anomaly to detect abnormal liquidity events
    # Use 60-bar mean as a baseline for 'normal' trading activity
    vol_ma = TS_MEAN(v, 60)
    vol_anomaly = v / vol_ma.replace(0, 1e-6)
    
    # Calculate Parkinson volatility (range-based) as a denominator to scale by intraday price dispersion
    # This filters out signals generated during low-volatility, low-information periods
    parkinson_vol = (LOG(h / l.replace(0, 1e-6)))**2
    parkinson_vol_smooth = TS_MEAN(parkinson_vol, 20)
    
    # Combine anomaly with volatility scaling; higher volume relative to mean AND lower volatility
    # often precedes institutional price discovery phases
    factor = vol_anomaly / (parkinson_vol_smooth.replace(0, 1e-6))
    
    # Apply DECAYLINEAR to stabilize the signal and enforce persistence, reducing churn
    # This is a stronger low-pass filter than EMA, improving turnover metrics
    smoothed_factor = DECAYLINEAR(factor, 20)
    
    # Return the smoothed volume-volatility anomaly; higher values represent strong liquidity pressure
    return smoothed_factor