from __future__ import annotations
import pandas as pd
from helper import RANK, TS_STD, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary components for price-volume interaction
    c = panel['close'].unstack('secid')
    w = panel['vwap'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    
    # Calculate relative price deviation from VWAP (vwap_dev) to capture microstructure pressure
    # Using (c - w) / c normalizes the magnitude across different price levels
    vwap_dev = (c - w) / c
    
    # Calculate Parkinson-like volatility proxy (range) to suppress high-uncertainty regimes
    # High-Low range represents price dispersion; a 20-bar rolling std of log range is used
    log_range = (h / l).apply(lambda x: x.apply(lambda y: 0 if y <= 0 else (y ** 0.5)))
    vol_proxy = TS_STD(log_range, 20)
    
    # Combine the price-volume signal with volatility scaling
    # Normalize by the vol_proxy so that high-volatility events contribute less to the final ranking
    raw_signal = vwap_dev / (vol_proxy + 1e-9)
    
    # Smooth the signal using DECAYLINEAR to reduce turnover and increase signal persistence
    # This helps in maintaining a better rank autocorrelation and reducing transaction costs
    smoothed_signal = DECAYLINEAR(raw_signal, 10)
    
    # Return the final ranked signal
    return RANK(smoothed_signal)