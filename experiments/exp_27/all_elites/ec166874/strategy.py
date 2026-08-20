from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives to wide format for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    
    # 1. Overnight Gap: Sentiment shift from previous close to current open
    gap = (open_p / close.shift(1) - 1)
    
    # 2. Corwin-Schultz Spread: Liquidity/microstructure-based cost estimator
    # Uses range properties to capture spread information, reducing momentum reliance
    high_low = np.log(high / low + 1e-9)**2
    # Rolling spread estimate over 20 days as proxy for illiquidity
    spread = high_low.rolling(20).mean()
    
    # 3. Market Lead-Lag: Capture stocks that deviate from market beta after a lag
    # CORR(ret.shift(1), mkt_ret) identifies names lagging the market adjustment
    lead_lag = CORR(ret.shift(1), mkt, 20)
    
    # 4. Volatility-Scaled Composite Signal
    # Combine microstructure and market-relative anomalies with normalization
    # Parkinson range estimate used for volatility scaling
    log_range_sq = (np.log(high / (low + 1e-9))**2) / (4 * np.log(2))
    vol_adj = log_range_sq.rolling(60).median().pow(0.5) + 1e-9
    
    # Composite: Gap + spread-weighted lead-lag mechanism
    raw_signal = (gap + lead_lag) / (spread + 1e-9)
    
    # 5. Smoothing: Increased EMA span to 120 bars to reduce turnover
    # This stabilizes the turnover regularizer penalty cost
    smoothed = EMA(raw_signal / vol_adj, span=120)
    
    # 6. Final Cross-Sectional Ranking: ZSCORE ensures stationary distribution
    # Optimal for beta-neutral projection and long/short book construction
    return ZSCORE(RANK(smoothed))