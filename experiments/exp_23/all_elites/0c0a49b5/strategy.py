from __future__ import annotations
import pandas as pd
from helper import REGBETA, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract adjusted close and market return for residualization
    c = panel['adj_close'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    v = panel['volume'].unstack('secid')
    
    # Calculate daily returns to identify idiosyncratic strength
    ret = c.pct_change(fill_method=None)
    
    # Estimate rolling beta over 250 bars to neutralize market exposure
    beta = REGBETA(ret, mkt_ret, 250)
    
    # Define residual returns: actual return minus market-correlated component
    resi = ret - beta.shift(1) * mkt_ret
    
    # Apply volume-weighted price-return trend divergence over a 60-bar window
    # This captures structural liquidity-flow anomalies rather than microstructure noise
    trend = EMA(resi * v, 60)
    
    # Return the trend factor; cross-sectional ranking is handled downstream in the harness
    return trend