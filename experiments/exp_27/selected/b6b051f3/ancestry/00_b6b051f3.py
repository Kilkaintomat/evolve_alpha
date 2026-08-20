from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, SHIFT, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and trading intensity data
    close = panel['close'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # Use 60-day window to capture structural trends
    window = 60
    
    # Calculate price return over the window
    price_ret = (close / SHIFT(close, window)) - 1
    
    # Calculate liquidity scaling factor (inverse turnover)
    liquidity_scale = 1.0 / (turnover.rolling(window).mean() + 1e-6)
    
    # Calculate beta to the market to detect liquidity-beta interaction
    # This captures how price trends interact with systematic risk
    beta = REGBETA(price_ret, mkt_ret, 250)
    
    # Build signal as price trend adjusted by liquidity and beta
    # Scaling by beta identifies names whose price trends are highly sensitive to market shocks
    signal = price_ret * liquidity_scale * beta
    
    # Smoothed signal using reduced window to improve responsiveness
    # 22 bars provides a balance between persistence and decay sensitivity
    smoothed_signal = EMA(signal, 22)
    
    # Standardize cross-sectionally for consistent ranking
    return ZSCORE(smoothed_signal)