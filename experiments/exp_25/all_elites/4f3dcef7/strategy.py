from __future__ import annotations
import pandas as pd
import numpy as np
from helper import SHIFT, EMA, RANK, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract primary price, volume, and return data
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # 1. Microstructure pressure: deviation of close from VWAP
    # Measures intraday price reversion tendencies
    price_pressure = (vwap - c) / (c + 1e-9)
    
    # 2. Amihud liquidity intensity: trailing 20-bar avg of abs(ret)/value
    # Highlights stocks where liquidity is constrained, leading to price distortions
    amihud = TS_MEAN(np.abs(ret) / (val + 1e-6), 20)
    
    # 3. Combine pressure and liquidity interaction
    # We target stocks with high pressure and specific liquidity profiles
    raw_signal = price_pressure * RANK(amihud)
    
    # 4. Smooth signal with 40-day EMA to reduce churn
    # Increased window to combat high signal turnover penalty
    smoothed = EMA(raw_signal, 40)
    
    # 5. Return cross-sectional rank for robustness
    # Final signal is a ranked distribution to ensure equal contribution across the cross-section
    return RANK(smoothed)