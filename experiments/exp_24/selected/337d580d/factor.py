from __future__ import annotations
import pandas as pd
from helper import RANK, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract prices and volume data for microstructure analysis
    c = panel['adj_close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    
    # Calculate execution pressure: relative position of close vs VWAP
    # This captures liquidity demand/supply imbalance rather than simple trend
    pressure = (c - vwap) / (vwap + 1e-9)
    
    # Calculate intraday volatility range (High-Low) to filter out noisy, wide-spread days
    # Normalizing by close price ensures scale-invariance
    vol_range = (h - l) / (c + 1e-9)
    
    # Combine pressure with an inverse volatility filter to prioritize cleaner price discovery
    # This forces the model to weigh higher confidence signals more heavily
    refined_signal = pressure / (vol_range + 1e-6)
    
    # Apply 60-bar linear decay to ensure signal persistence and reduce churn
    # This aligns the factor with longer-term trends, improving the autocorrelation
    smoothed_signal = DECAYLINEAR(refined_signal, 60)
    
    # Final cross-sectional ranking to produce the alpha factor
    return RANK(smoothed_signal)