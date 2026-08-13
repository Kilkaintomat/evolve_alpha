from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data into wide format for cross-sectional operations
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    value = panel['value'].unstack('secid')
    
    # Institutional flow proxy: (close - vwap) / close
    # Measures intraday price-volume divergence, identifying potential accumulation/distribution
    price_flow = (close - vwap) / (close + 1e-9)
    
    # Parkinson Volatility: (high/low range)^2, normalized to capture intraday noise
    # Using a 60-bar window for better stability than the previous 20-bar window
    parkinson_vol = (np.log(high / low) ** 2).rolling(60).mean() / (4 * np.log(2))
    
    # Liquidity impact normalization: Rank-based inverse price impact
    # Prevents outliers in low-liquidity stocks from blowing up signal magnitude
    impact = value / (volume + 1e-9)
    liquidity_factor = RANK(1.0 / (impact + 1e-9))
    
    # Combine flow proxy with volatility-scaling and liquidity-rank
    # Signal = (Flow / Volatility) * Liquidity_Strength
    raw_signal = (price_flow / (np.sqrt(parkinson_vol) + 1e-9)) * liquidity_factor
    
    # Apply heavy temporal smoothing (100 days) to drastically reduce turnover
    # This forces the factor to capture persistent, multi-month microstructure trends
    smoothed_signal = DECAYLINEAR(raw_signal, 100)
    
    # Final cross-sectional ranking as the alpha factor
    return RANK(smoothed_signal)