from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RSQUARE_T, RANK, TS_STD, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector processing
    # c = price, v = volume, r = daily return
    c = panel['close'].unstack('secid')
    v = panel['value'].unstack('secid')
    r = panel['ret'].unstack('secid')

    # 1. Price-Volume Interplay: Trend linearity vs volume-based liquidity
    # RSQUARE_T measures the quality of the price trend over 30 days
    linearity = RSQUARE_T(c, 30)
    
    # Detect abnormal volume to isolate liquidity-fueled trends
    turnover_ratio = v / (TS_MEAN(v, 60).replace(0, 1e-9))
    vol_weight = RANK(turnover_ratio)
    
    # 2. Volatility-Normalization: Penalize high-volatility price trends
    # Use a 20d standard deviation to calculate risk-adjusted trend intensity
    vol_norm = TS_STD(r, 20)
    
    # Combine linearity with volume confirmation, normalized by realized volatility
    raw_signal = (linearity * vol_weight) / (vol_norm + 1e-9)
    
    # 3. Dynamic Refresh: Incorporate short-term reversal to mitigate signal staleness
    # A 5-day reversal component helps refresh the signal and prevents stagnation
    rev = RANK(r.rolling(5).sum())
    
    # Composite signal: trend-following with liquidity/volatility constraints and reversal refresh
    final_signal = RANK(raw_signal) - 0.2 * rev
    
    # Final cross-sectional ranking
    # Returns the wide matrix of ranked signals ready for execution
    return RANK(final_signal)