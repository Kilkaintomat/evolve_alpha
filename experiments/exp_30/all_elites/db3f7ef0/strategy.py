from __future__ import annotations
import pandas as pd
from helper import ZSCORE, REGBETA, SHIFT, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data into wide format for cross-sectional operations
    adj_c = panel['adj_close'].unstack('secid')
    low = panel['low'].unstack('secid')
    high = panel['high'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # Calculate beta-neutral returns for idiosyncratic alpha discovery
    beta = REGBETA(ret, mkt_ret, 250)
    res_ret = ret - beta.shift(1) * mkt_ret
    
    # Compute idiosyncratic distance to 60-bar support (idiosyncratic momentum anchor)
    # This captures mean-reversion potential relative to local support levels
    support = adj_c.rolling(60).min()
    dist_to_support = (adj_c - support) / (adj_c + 1e-9)
    
    # Volume normalization: prioritize signals supported by high trading activity
    # This filters out low-conviction price moves and reduces noise
    rel_vol = vol / vol.rolling(60).mean()
    
    # Parkinson volatility normalization to dampen high-noise regimes
    # Parkinson range provides a more stable estimate of intraday volatility than raw returns
    parkinson_vol = (high / (low + 1e-9)).rolling(60).mean()
    
    # Construct final alpha: idiosyncratic support distance scaled by activity and volatility
    # We use a 60-bar decay to enforce persistence and reduce churn-driven costs
    raw_alpha = (dist_to_support * rel_vol) / (parkinson_vol + 1e-9)
    smoothed_alpha = DECAYLINEAR(raw_alpha, 60)
    
    # Return ZSCORE to maintain consistent cross-sectional ranking
    return ZSCORE(smoothed_alpha)