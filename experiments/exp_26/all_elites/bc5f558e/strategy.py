from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, SHIFT, TS_STD, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary components: price and volume
    close = panel['adj_close'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # Calculate short-term price drift (5-day) to reduce autocorrelation
    ret_5d = (close / SHIFT(close, 5)) - 1.0
    
    # Calculate abnormal volume to normalize price signal
    avg_vol = TS_MEAN(volume, 20)
    abnormal_vol = volume / (avg_vol + 1e-12)
    
    # Combine price drift with volume flow to prioritize high-conviction moves
    signal = ret_5d * abnormal_vol
    
    # Standardize to handle volatility-adjusted ranking across names
    volatility = TS_STD(ret_5d, 20)
    z_signal = ZSCORE(signal / (volatility + 1e-12))
    
    # Macro-regime tilt: condition signal on the 60-day trend of USDRUB
    # This helps adapt to different volatility regimes in the Russian market
    usd_trend = (usdrub / SHIFT(usdrub, 60)) - 1.0
    
    # Apply the macro tilt as a cross-sectional multiplier
    # If currency is trending, we shift the factor sensitivity
    final_factor = z_signal * (1.0 + usd_trend)
    
    return final_factor