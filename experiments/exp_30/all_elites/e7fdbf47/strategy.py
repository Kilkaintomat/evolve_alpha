from __future__ import annotations
import pandas as pd
from helper import RANK, EMA, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack dataframes for cross-sectional processing
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # Calculate raw returns and beta-neutralize to remove market exposure
    ret = c.pct_change(fill_method=None)
    beta = REGBETA(ret, mkt_ret, 250) # Estimate trailing beta
    res_ret = ret - beta.shift(1) * mkt_ret # Neutralize by subtracting beta * mkt
    
    # Liquidity-conditioned reversal: return weighted by inverse volume
    # Higher volume indicates more liquidity, dampening the reversal effect
    # Using EMA(100) to ensure signal smoothness and reduce turnover
    # Adding a small eps to avoid division by zero
    vol_weight = 1.0 / (v + 1e-6)
    signal = EMA(res_ret * vol_weight, 100)
    
    # Rank cross-sectionally to create the alpha factor
    # Inverse signal because we want reversal (negative correlation with past returns)
    return RANK(-signal)