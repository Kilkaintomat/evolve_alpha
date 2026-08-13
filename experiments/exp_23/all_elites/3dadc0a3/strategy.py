from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, ZSCORE, RANK, TS_MEAN, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data for cross-sectional processing
    # Using adj_close for returns and volume for liquidity estimation
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # 1. Overnight gap: capture jump risk and intraday mean reversion potential
    # Using shifted close to prevent look-ahead bias in the gap calculation
    gap = (o / c.shift(1)) - 1
    
    # 2. Amihud liquidity proxy: turnover / abs(return)
    # Normalizing gap by inverse-Amihud filters out noise in illiquid, high-volatility stocks
    amihud = turnover / (ret.abs() + 1e-8)
    liq_adj = 1.0 / (amihud.rolling(20).mean() + 1e-8)
    
    # 3. Market-regime scaling: continuous sentiment using exponential moving average
    # Replaces binary trend condition to allow smoother regime adaptation
    mkt_sentiment = EMA(mkt, 20)
    
    # 4. Hybridize: interaction of gap, liquidity, and sentiment
    # This interaction ensures we only take gaps that align with trend and are backed by liquidity
    raw_signal = gap * liq_adj * mkt_sentiment
    
    # 5. Temporal smoothing: enforce persistency and consistency
    # DECAYLINEAR(30) is chosen to balance responsiveness and signal turnover reduction
    smoothed = DECAYLINEAR(raw_signal, 30)
    
    # 6. Final cross-sectional normalization via ZSCORE
    # Ensures the factor is standard-normal and robust to cross-sectional outliers
    return ZSCORE(smoothed)