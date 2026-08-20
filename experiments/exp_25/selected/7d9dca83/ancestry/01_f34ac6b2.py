from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA, TS_MEAN, TS_STD, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    t = panel['turnover'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # 1. Microstructure: Normalized VWAP divergence
    # Captures mean-reversion potential relative to volume-weighted pricing
    divergence = (c - vw) / (vw + 1e-9)
    
    # 2. Overnight component: Captures gap risk/opportunity
    # Shifted to avoid look-ahead; uses yesterday's close to today's open
    gap = (o / c.shift(1)) - 1.0
    
    # 3. Microstructure Risk: Amihud liquidity proxy
    # Penalizes illiquidity (high return volatility per unit of value traded)
    amihud = (ret.abs()) / (val + 1e-9)
    
    # 4. Signal Integration: Combine pressure, gap, and liquidity friction
    # ZSCORE standardizes components before blending for cross-sectional stability
    combined = ZSCORE(divergence) + ZSCORE(gap) - ZSCORE(amihud)
    
    # 5. Market-neutralization: Focus on stock-specific alpha
    # Use 60-bar window for beta to better track current volatility regimes
    beta_est = REGBETA(combined, mkt, 60)
    residual = combined - (beta_est.shift(1) * mkt)
    
    # 6. Persistence: 20-bar EMA to capture faster alpha signals
    # Reducing window from 126 to 20 avoids masking transient but profitable signals
    smoothed = EMA(residual, 20)
    
    # 7. Final ranking for cross-sectional stability
    return RANK(smoothed)