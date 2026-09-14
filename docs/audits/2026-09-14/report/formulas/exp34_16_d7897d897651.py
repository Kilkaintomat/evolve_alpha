from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, RANK, REGBETA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # Calculate mean-reversion component: (price - mean) / std
    # Using a shorter 50-bar window to increase responsiveness
    m = TS_MEAN(c, 50)
    s = TS_STD(c, 50)
    price_mr = (c - m) / (s + 1e-12)
    
    # Calculate residual component to neutralize market beta
    # REGBETA captures the idiosyncratic price movement relative to the index
    beta = REGBETA(c, mkt, 50)
    residual = c - beta * mkt
    
    # Volume growth component (relative to 50-bar mean)
    v_mean = TS_MEAN(v, 50)
    vol_growth = (v - v_mean) / (v_mean + 1e-12)
    
    # Combine price reversion and volume growth, scaled by residualized price
    combined = (price_mr + vol_growth) * residual
    
    # Return a ranked signal for cross-sectional stability
    return RANK(combined)