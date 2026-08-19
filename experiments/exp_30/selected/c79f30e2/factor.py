from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, RANK, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing components for signal construction
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    
    # Overnight gap reversal: exploit structural liquidity shifts from close to open
    gap = (c.shift(1) - o) / (c.shift(1) + 1e-9)
    
    # Intraday reversal: vwap to close ratio measures intraday selling/buying exhaustion
    intraday = (v - c) / (c + 1e-9)
    
    # Normalize components to handle scale differences
    # Scale the gap by 252-bar volatility to reduce noise from high-volatility stocks
    gap_vol = TS_STD(gap, 252)
    scaled_gap = ZSCORE(gap / (gap_vol + 1e-9))
    scaled_intraday = ZSCORE(intraday)
    
    # Combine signals with weights favoring the more persistent overnight gap anomaly
    # 0.7 for gap, 0.3 for intraday pressure based on observed decay properties
    signal = 0.7 * scaled_gap + 0.3 * scaled_intraday
    
    # Use 60-bar DECAYLINEAR to enforce long-term persistence and lower turnover costs
    # This forces the factor to act as a structural ranker, reducing the turnover penalty
    smoothed_signal = DECAYLINEAR(signal, 60)
    
    # Final cross-sectional rank for stable long-only book execution
    return RANK(smoothed_signal)