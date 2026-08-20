from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, SHIFT, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data into wide panels for cross-sectional operations
    adj_c = panel['adj_close'].unstack('secid')
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # Beta-residualization to focus on idiosyncratic alpha
    # Using 250-bar window for stable beta estimation as per standard practice
    beta = REGBETA(ret, mkt, 250)
    resi_ret = ret - beta.shift(1) * mkt
    
    # Intraday microstructure components:
    # 1. Overnight gap: measures overnight sentiment, prone to mean reversion.
    # 2. VWAP distance: measures liquidity pressure (price vs average trade price).
    # 3. Relative volume: normalize volume to highlight abnormal execution pressure.
    overnight_ret = (o / SHIFT(adj_c, 1)) - 1
    intraday_pressure = (c / v) - 1
    rel_vol = vol / vol.rolling(60).median() # Highlight periods of abnormal activity
    
    # Combine idiosyncratic return with microstructure pressure signals
    # Use relative volume to prioritize pressure when liquidity demand is high
    raw_alpha = resi_ret - (0.5 * overnight_ret) - (0.5 * intraday_pressure * rel_vol)
    
    # Smoothing with a 45-bar decay to improve signal persistence and significantly
    # reduce signal turnover, addressing the turnover penalty observed in parent.
    smoothed_alpha = DECAYLINEAR(raw_alpha, 45)
    
    # Cross-sectional normalization to ensure the ranking is robust
    # and centered across the liquid universe.
    return ZSCORE(smoothed_alpha)