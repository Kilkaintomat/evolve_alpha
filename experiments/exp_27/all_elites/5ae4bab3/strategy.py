from __future__ import annotations
import pandas as pd
from helper import SCALE, ZSCORE, DECAYLINEAR, REGBETA, SIGN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core price/volume data
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    tr = panel['turnover'].unstack('secid') # Turnover ratio for liquidity insight
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # 1. Capture liquidity pressure via Close/VWAP divergence
    # Divergence from VWAP represents a persistent microstructure anomaly
    divergence = (c / vw) - 1
    
    # 2. Smooth signal over 60 days to survive T+1 execution lag and reduce turnover
    # Using DECAYLINEAR to give more weight to recent information
    smoothed_alpha = DECAYLINEAR(divergence, 60)
    
    # 3. Residualize against market return to isolate idiosyncratic skill
    # Using 60-bar window for faster adaptation to regime-specific beta shifts
    beta = REGBETA(panel['ret'].unstack('secid'), mkt_ret, 60).shift(1)
    residual = smoothed_alpha - beta * mkt_ret
    
    # 4. Liquidity-weighted tilt
    # Multiply by turnover ratio to prioritize high-conviction signals in liquid names
    # This mitigates slippage and improves the selection book quality
    liquidity_tilted = residual * DECAYLINEAR(tr, 20)
    
    # 5. Normalization for robust cross-sectional ordering
    # SCALE/ZSCORE ensures consistent input for the book projection mechanism
    return SCALE(ZSCORE(liquidity_tilted))