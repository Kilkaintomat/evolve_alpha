from __future__ import annotations
import pandas as pd
from helper import RANK, TS_STD, SMA_CN, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract close prices and turnover ratios to build a liquidity-aware factor
    c = panel['close'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # Calculate 20-day momentum (log return-like proxy) for trend identification
    # Using SMA_CN ensures stability against daily noise as requested by fragility insights
    momentum = SMA_CN(c / SHIFT(c, 20) - 1.0, 20, 1)
    
    # Calculate rolling volatility to normalize the momentum signal
    # This penalizes high-volatility periods that lead to poor Martin ratios
    vol = SMA_CN(TS_STD(c.pct_change(fill_method=None), 20), 20, 1)
    
    # Scale momentum by volatility to flatten the signal
    risk_adj_momentum = momentum / (vol + 1e-6)
    
    # Apply a liquidity filter: invert turnover to prioritize stable, liquid names
    # This mitigates the impact of high-turnover noise observed in previous iterations
    liquidity_weight = 1.0 / (SMA_CN(turnover, 20, 1) + 1e-6)
    
    # Final cross-sectional ranking to produce the alpha factor
    # Rank ensures neutral and stable exposure across the cross-section
    return RANK(risk_adj_momentum * liquidity_weight)