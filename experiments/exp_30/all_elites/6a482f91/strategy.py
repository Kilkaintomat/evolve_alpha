from __future__ import annotations
import pandas as pd
from helper import RANK, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking columns to wide format for cross-sectional operations
    c = panel['adj_close'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # Calculate raw returns
    ret = c.pct_change(fill_method=None)
    
    # Estimate beta using a 250-bar rolling window to ensure stability
    beta = REGBETA(ret, mkt, 250)
    
    # Neutralize returns by subtracting the market contribution: residual = ret - beta * mkt_ret
    # Lagging beta by one bar to prevent look-ahead bias as per framework rules
    residual_ret = ret - beta.shift(1) * mkt
    
    # Use a 100-bar EMA to capture stable momentum trends while reducing noise
    # EMA is more robust than short windows for persistent signal generation
    momentum = EMA(residual_ret, 100)
    
    # Rank the cross-section to generate the final alpha signal
    # RANK() provides the cross-sectional ordering required by the harness
    return RANK(momentum)