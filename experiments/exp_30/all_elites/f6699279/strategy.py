from __future__ import annotations
import pandas as pd
from helper import RANK, ZSCORE, TS_MEAN, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack required fields for cross-sectional processing
    c = panel['close'].unstack('secid')
    adj = panel['adj_close'].unstack('secid')
    ret = adj.pct_change(fill_method=None)
    mkt = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # Beta-neutralize returns to isolate stock-specific skill
    # Use 250 bars to estimate stable beta
    beta = REGBETA(ret, mkt, 250)
    res_ret = ret - beta.shift(1) * mkt
    
    # Calculate liquidity-adjusted momentum using a 60-bar window
    # This captures structural trend instead of noisy short-term price variance
    # Using ZSCORE to provide continuous cross-sectional distribution
    momentum = ZSCORE(res_ret.rolling(60).mean())
    
    # Incorporate relative liquidity (Volume / ADV60) to avoid illiquid traps
    # This modulates the momentum score by local liquidity conditions
    adv = vol.rolling(60).mean()
    rel_vol = vol / adv
    
    # Combine momentum and liquidity into a final score
    # Smoothing with 20-bar EMA reduces signal churn and turnover penalty
    signal = (momentum * rel_vol).ewm(span=20, adjust=False).mean()
    
    # Return the ranked cross-section for the final signal
    return RANK(signal)