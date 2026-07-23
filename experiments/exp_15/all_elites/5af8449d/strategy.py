from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, RANK, DELTA, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract basic features for liquidity and trend calculation
    c = panel['adj_close'].unstack('secid')
    v = panel['value'].unstack('secid')
    fx = panel['usdrub'].unstack('secid')
    
    # Calculate absolute returns as proxy for volatility
    abs_ret = (c / SHIFT(c, 1) - 1.0).abs()
    
    # Amihud-style illiquidity: normalized by ruble turnover. 
    # High values suggest higher liquidity risk/price impact.
    illiquidity = abs_ret / (v + 1e-9)
    
    # Smooth the illiquidity over 60 days to align with 'slow and smooth' profiles
    smoothed_illiquidity = TS_MEAN(illiquidity, 60)
    
    # Calculate USDRUB trend (60-bar delta) to condition on macro environment
    fx_trend = DELTA(fx, 60)
    
    # Factor: Liquidity risk amplified by the FX trend. 
    # We want to capture names with high liquidity risk when FX is trending.
    # Using rank to keep distribution stable per bar.
    raw_factor = smoothed_illiquidity * fx_trend
    
    # Cross-sectional rank-normalization to ensure stability and reduce churn
    return RANK(raw_factor)