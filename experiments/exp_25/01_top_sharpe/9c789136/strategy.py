from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, SHIFT, REGBETA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data into wide format for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Beta-neutralization: Filter out idiosyncratic performance
    # Prevents market drift from polluting the alpha signal
    beta = REGBETA(ret, mkt, 252)
    res_ret = ret - (beta.shift(1) * mkt)
    
    # 2. Microstructure signals: VWAP pressure and Overnight gaps
    # Capture liquidity imbalance and information leakage
    pressure = (c - vwap) / (c + 1e-9)
    gap = (o - SHIFT(c, 1)) / (SHIFT(c, 1) + 1e-9)
    
    # 3. Volatility Scaling: Normalize by 20-day return risk
    # Penalize high-volatility regime assets to improve Sharpe
    vol_norm = 1.0 / (TS_STD(ret, 20) + 1e-9)
    
    # 4. Integrate Signal: Combine microstructure with residual return information
    # Using residuals helps isolate relative-value strength
    combined = (pressure + gap + res_ret) * vol_norm
    
    # 5. Persistence Optimization: Increase window to 40 for stability
    # DECAYLINEAR balances responsiveness and turnover control
    smoothed = DECAYLINEAR(combined, 40)
    
    # 6. Final Ranking: Return cross-sectional ordering
    return RANK(smoothed)