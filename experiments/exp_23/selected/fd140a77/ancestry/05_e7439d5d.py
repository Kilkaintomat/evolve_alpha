from __future__ import annotations
import pandas as pd
from helper import TS_MEAN, SHIFT, REGBETA, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract prices and market context for beta neutralization
    adj_c = panel['adj_close'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # Calculate raw returns
    returns = adj_c.pct_change(1)
    
    # Compute beta relative to market
    beta = REGBETA(returns, mkt_ret, 252)
    
    # Residualize returns to strip out market-wide beta sensitivity
    # This forces the factor to focus on idiosyncratic movement
    residual_ret = returns - (beta.shift(1) * mkt_ret)
    
    # Capture directional count via up/down movement share
    # Use a decay-weighted window to improve recency response
    up = (residual_ret > 0).astype(float)
    dn = (residual_ret < 0).astype(float)
    
    # Smooth the signal using a decay-weighted trend to reduce turnover
    # and improve the stability of the long-only book ranking
    signal = DECAYLINEAR(TS_MEAN(up, 40) - TS_MEAN(dn, 40), 20)
    
    # Normalize by trailing volume to account for microstructure liquidity
    # weighting, ensuring the ranking favors efficient, liquid price discovery
    signal = signal * (vol / vol.rolling(60).median())
    
    return signal