from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, SHIFT, TS_CORR, RSQUARE_T, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for efficient cross-sectional processing
    adj_c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Overnight Gap: Sentiment signal for idiosyncratic overnight moves
    # Conditioned on market regime to ensure structural relevance
    gap = (o / SHIFT(c, 1)) - 1.0
    gap_regime = TS_CORR(gap, mkt_ret, 20)
    gap_signal = gap * gap_regime
    
    # 2. Faster Momentum: Use DECAYLINEAR(20) to capture short-term reversion/trend
    # Reduces signal lag compared to 60-day windows and improves autocorrelation
    fast_mom = DECAYLINEAR(ret, 20)
    
    # 3. Microstructure: Amihud liquidity proxy
    # Captures frictions (turnover per unit of price change) to differentiate from momentum
    amihud = turnover / (ret.abs() + 1e-6)
    
    # 4. Tail Risk Control: Parkinson volatility penalty
    # High range-based vol indicates potential tail risk; suppressing these improves Martin ratio
    parkinson = (h / l).apply(np.log).pow(2)
    
    # 5. Composite signal generation
    # Combine gap, fast momentum, trend strength, and liquidity metrics
    # All components are RANKed to ensure robust cross-sectional interaction
    raw_signal = RANK(fast_mom) + RANK(gap_signal) - RANK(parkinson) + RANK(amihud)
    
    # 6. Final normalization and smoothing
    # Use EMA to control final churn while remaining responsive to regime shifts
    return ZSCORE(EMA(raw_signal, 3))