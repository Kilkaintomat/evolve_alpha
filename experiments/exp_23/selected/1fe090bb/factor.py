from __future__ import annotations
import pandas as pd
import numpy as np
from helper import TS_MEAN, REGBETA, DECAYLINEAR, SIGNEDPOWER, TS_MIN, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract prices, market context, and volume for signal generation
    adj_c = panel['adj_close'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # Calculate raw daily returns
    returns = adj_c.pct_change(1)
    
    # Compute 252-day trailing beta to facilitate idiosyncratic return extraction
    beta = REGBETA(returns, mkt_ret, 252)
    
    # Residualize returns to strip market-wide beta sensitivity
    # Focuses the model on stock-specific alpha potential
    residual_ret = returns - (beta.shift(1) * mkt_ret)
    
    # Replace binary up/down counts with magnitude-sensitive signed power
    # SIGNEDPOWER(x, 0.5) captures momentum intensity without being overwhelmed by outliers
    mag_signal = SIGNEDPOWER(residual_ret, 0.5)
    
    # Apply 60-bar decay-weighted window to improve persistence and decrease turnover
    # Larger windows favor slower, more stable long-only book transitions
    smoothed_signal = DECAYLINEAR(mag_signal, 60)
    
    # Path quality filter: Penalize stocks hitting local minima (extreme reversal zones)
    # TS_MIN helps avoid names trapped in deep, short-term drawdowns
    path_filter = (adj_c / TS_MIN(adj_c, 20)) - 1
    
    # Combine the persistence signal with the path-quality filter
    factor = smoothed_signal * path_filter
    
    # Normalize by trailing volume (relative to 60-bar median) to weight toward high-liquidity names
    # This ensures the final signal respects efficient market price discovery
    signal = factor * (vol / vol.rolling(60).median())
    
    # Final cross-sectional ranking to ensure stable book holdings
    return RANK(signal)