from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking columns to wide format for cross-sectional operations
    c = panel['adj_close'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # Calculate Amihud illiquidity (30-bar rolling) to identify liquidity frictions
    # Higher friction often implies higher risk-adjusted return potential
    amihud = (ret.abs() / val.replace(0, 1e-6)).rolling(30).mean()
    
    # Calculate price momentum (60-bar) to avoid picking names in a persistent bearish trap
    # This filters the reversal logic against the broader trend
    trend = c.pct_change(60)
    
    # Intraday price pressure: relative gap between close and vwap
    # A negative pressure (c < vwap) often predicts a snap-back in liquidity
    vwap = panel['vwap'].unstack('secid')
    pressure = (c / vwap) - 1
    
    # Mechanism: Liquidity-gated reversal
    # We flip the pressure signal to capture mean-reversion, 
    # but weight it by the inverse of the liquidity friction to prioritize stable names
    raw_alpha = -1.0 * pressure * (1.0 / (1.0 + amihud)) + (0.5 * trend)
    
    # Exponential smoothing to lower turnover and autocorrelation (decay 60 bars)
    # 60-bar decay extends the information horizon to fit the 3bp execution cost
    smoothed_alpha = EMA(raw_alpha, 60)
    
    # Final cross-sectional normalization for stable rankings
    return ZSCORE(smoothed_alpha)