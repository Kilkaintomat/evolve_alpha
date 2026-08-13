from __future__ import annotations
import pandas as pd
from helper import RANK, TS_MEAN, TS_SUM, TS_CORR, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract raw data into wide format
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # Calculate liquidity-adjusted turnover (ADV60)
    adv60 = TS_MEAN(val, 60)
    
    # Signal 1: Price-Volume Divergence relative to trend
    # Use rank-based correlation of mid-price and ADV to detect flow-induced drift
    mid = (h + lo) * 0.5
    lhs = ZSCORE(RANK(TS_CORR(mid, TS_SUM(adv60, 20), 10)))
    
    # Signal 2: Microstructure / Reversal component
    # Low-volume price sensitivity measured against volume flow
    rhs = ZSCORE(RANK(TS_CORR(lo, v, 10)))
    
    # Combine signals: Continuous ranking difference
    # We subtract LHS from RHS to capture the divergence instead of a binary threshold
    raw_factor = rhs - lhs
    
    # Apply EMA to force persistence and reduce daily turnover churn
    # Persistence reduces the turnover regularizer penalty significantly
    smoothed_factor = EMA(raw_factor, 10)
    
    return smoothed_factor