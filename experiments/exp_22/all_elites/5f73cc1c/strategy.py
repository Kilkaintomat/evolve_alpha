from __future__ import annotations
import pandas as pd
import numpy as np
from helper import TS_MEAN, TS_STD, RANK, ZSCORE, SCALE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract relevant price and volume data for microstructure metrics
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c_prev = c.shift(1)
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Overnight Gap: capture information from close to next open
    # Scaled by 20-day volatility to prioritize consistent, predictable gaps
    gap = (o - c_prev) / c_prev
    vol_norm = TS_STD(ret, 20).replace(0.0, np.nan)
    scaled_gap = gap / vol_norm
    
    # 2. Amihud-like Liquidity Pressure: price impact per unit volume
    # Measures how much it costs to move price, reflecting microstructure friction
    # Using 20-day trailing mean to ensure stable estimation
    price_impact = TS_MEAN(abs(ret) / (vol + 1e-9), 20)
    
    # 3. Combine signals: prioritize stocks with high gap conviction and low liquidity friction
    # Using ZSCORE for cross-sectional normalization to maintain stable rank distribution
    alpha = -1.0 * ZSCORE(scaled_gap) + ZSCORE(price_impact)
    
    # 4. Final smoothing via RANK and SCALE to ensure consistent cross-sectional properties
    # Helps in reducing factor turnover while maintaining the signal's information decay profile
    return SCALE(RANK(alpha))