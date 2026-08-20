from __future__ import annotations
import pandas as pd
from helper import RANK, TS_MAX, TS_RANK, TS_CORR, TS_MEAN, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data into wide format for cross-sectional operations
    c = panel['close'].unstack('secid')
    lo = panel['low'].unstack('secid')
    hi = panel['high'].unstack('secid')
    val = panel['value'].unstack('secid')
    turn = panel['turnover'].unstack('secid')
    
    # Parkinson range as a volatility proxy to normalize extreme movers
    parkinson = (hi / lo).apply(lambda x: x.rolling(20).apply(lambda y: (y**2).mean() / 4.39)) 
    
    # Momentum component: distance from 20-day high, normalized by range
    # Longer lookback (20) captures structural trends vs short-term noise
    mom = RANK(c - TS_MAX(c, 20))
    
    # Liquidity-conditioned microstructure signal: correlation of volume and price lows
    # Increased window to 20 to reduce churn and signal turnover
    struct_signal = TS_RANK(TS_CORR(val, lo, 20), 20)
    
    # Combine signals linearly instead of power-based to avoid extreme scaling
    # Add a liquidity weight (turnover) to filter out crowding into low-liquidity names
    raw_factor = (0.6 * mom) + (0.4 * struct_signal)
    
    # Apply volatility scaling to dampen high-volatility tail effects
    factor_vol_scaled = raw_factor / (parkinson + 0.01)
    
    # Apply EMA smoothing to reduce signal churn (turnover reduction)
    # Alpha=0.2 provides a 5-day effective lookback for the signal decay
    smoothed_factor = EMA(factor_vol_scaled, 5)
    
    # Final cross-sectional ranking to ensure robustness in the long-only book
    return RANK(smoothed_factor * RANK(turn))