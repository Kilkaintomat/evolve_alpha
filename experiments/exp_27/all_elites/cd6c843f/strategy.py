from __future__ import annotations
import pandas as pd
from helper import RANK, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract necessary inputs for microstructure analysis
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # Calculate Amihud-inspired liquidity shock: absolute return normalized by volume turnover
    # Adding small constant to prevent division by zero
    amihud = ret.abs() / (val + 1e-9)
    
    # Estimate residual component to remove beta exposure (idiosyncratic focus)
    # Using rolling 60-bar window for stable beta estimation
    beta = REGBETA(ret, mkt_ret, 60)
    residual_amihud = amihud - beta * mkt_ret
    
    # Incorporate macro regime conditioning (USDRUB trend over 20 bars)
    # Sign of USDRUB move modulates the liquidity impact
    usdrub_trend = usdrub.pct_change(20)
    macro_conditioned_alpha = residual_amihud * usdrub_trend
    
    # Apply EMA smoothing to reduce rank turnover and churn (addressing signal decay bottleneck)
    # Decay factor set to 20 to balance signal responsiveness with persistence
    smoothed_factor = EMA(macro_conditioned_alpha, 20)
    
    # Standardize via rank to ensure neutral cross-sectional signal distribution
    return RANK(smoothed_factor)