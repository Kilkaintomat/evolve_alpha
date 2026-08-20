from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, ZSCORE, DECAYLINEAR, SHIFT, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # 1. Microstructure: Decompose into overnight gap and intraday residual
    # Overnight: normalized by prior close
    overnight = (open_p / SHIFT(close, 1)) - 1
    # Intraday: price movement during trading hours
    intraday = (close / open_p) - 1
    
    # Normalize by range-based volatility to focus on info-driven returns
    range_vol = (high / low) - 1 + 1e-6
    raw_signal = (overnight + intraday) / range_vol
    
    # 2. Liquidity weighting: Use relative turnover to identify abnormal volume shocks
    # Focuses on liquidity-risk premia rather than just size
    rel_turnover = turnover / (TS_MEAN(turnover, 20) + 1e-6)
    weighted_signal = raw_signal * rel_turnover
    
    # 3. Temporal smoothing: Moderate decay window for improved adaptability
    # 30 days balances persistence with responsiveness to mean-reversion
    smoothed = DECAYLINEAR(weighted_signal, 30)
    
    # 4. Final cross-sectional ranking
    # ZSCORE/RANK ensures the factor is stable for beta-neutral projection
    return ZSCORE(RANK(smoothed))