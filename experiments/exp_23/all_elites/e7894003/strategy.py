from __future__ import annotations
import pandas as pd
from helper import RANK, TS_STD, DECAYLINEAR, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core data components
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    
    # Calculate relative price position in the H-L range (0 to 1)
    # Normalization prevents division by zero in flat ranges
    range_pos = (c - lo) / (h - lo + 1e-6)
    
    # Normalize volume by its recent mean to identify abnormal liquidity activity
    # Uses a 20-bar lookback for dynamic liquidity baseline
    vol_norm = v / v.rolling(20, min_periods=10).mean()
    
    # Combine price action with liquidity pressure
    # This captures momentum that is backed by abnormal volume
    liquidity_momentum = range_pos * vol_norm
    
    # Smooth the factor to reduce churn (autocorrelation improvement)
    # 30-day DECAYLINEAR filters out ephemeral microstructure noise
    smoothed = DECAYLINEAR(liquidity_momentum, 30)
    
    # Incorporate volatility regime as a dampening factor to avoid high-risk assets
    # Prevents exposure to extreme, non-linear volatility regimes
    vol_regime = TS_STD(c.pct_change(fill_method=None), 20)
    factor = smoothed / (vol_regime + 1e-6)
    
    # Return ZSCORE to standardize across the cross-section
    # This centers the signal and enhances rank stability
    return ZSCORE(factor)