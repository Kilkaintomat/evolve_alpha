from __future__ import annotations
import pandas as pd
from helper import EMA, TS_STD, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core data extraction
    c = panel['close'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    
    # 1. Microstructure: Normalized price-to-VWAP divergence
    # Capture short-term liquidity dislocations relative to VWAP
    divergence = (c / (v + 1e-12)) - 1.0
    
    # 2. Trend Persistence: Normalized distance from long-term mean
    # Use 60-day EMA as a baseline to capture persistent directional trends
    trend = (c / EMA(c, 60)) - 1.0
    
    # 3. Volatility Normalization: Dampen high-volatility noise
    # Use 60-day trailing stdev to scale both components uniformly
    vol = TS_STD(c, 60) + 1e-9
    
    # Combine signals and apply 40-day EMA smoothing to reduce turnover
    # This forces responsiveness to be stable over longer, more meaningful periods
    signal = EMA(divergence / vol + trend / vol, 40)
    
    # Normalize cross-sectionally to ensure valid long-short book construction
    # ZSCORE provides the required scale-invariance for the orthogonal projection
    return ZSCORE(signal)