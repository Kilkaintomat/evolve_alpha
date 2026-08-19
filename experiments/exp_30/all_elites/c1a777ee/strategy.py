from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, SHIFT, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking data into wide panels for cross-sectional operations
    adj_c = panel['adj_close'].unstack('secid')
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # Beta-residualization to focus on idiosyncratic alpha
    # Using 250-bar window for stable beta estimation
    beta = REGBETA(ret, mkt, 250)
    resi_ret = ret - beta.shift(1) * mkt
    
    # Intraday microstructure components:
    # 1. Overnight gap: measures overnight sentiment, prone to mean reversion.
    # 2. VWAP distance: measures liquidity pressure (price vs average trade price).
    overnight_ret = (o / SHIFT(adj_c, 1)) - 1
    intraday_pressure = (c / v) - 1
    
    # Incorporate price-volume interaction using a liquidity pressure proxy
    # Abnormal volume can signal exhaustion in existing trends
    rel_vol = vol / vol.rolling(60).mean()
    
    # Combine idiosyncratic return with microstructure and volume signals
    # Mean reversion logic: negative weights on momentum-like proxies
    raw_alpha = resi_ret - (0.3 * overnight_ret) - (0.3 * intraday_pressure) + (0.1 * rel_vol)
    
    # Smoothing with a 60-bar decay to improve stability and reduce signal turnover,
    # addressing the churn observed in previous iterations.
    smoothed_alpha = DECAYLINEAR(raw_alpha, 60)
    
    # Cross-sectional normalization to ensure the ranking is robust
    # and centered across the liquid universe.
    return ZSCORE(smoothed_alpha)