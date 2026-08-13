from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core primitives for daily processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    close_prev = close.shift(1)
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Volume-Weighted Momentum: Faster decay (60d) to improve recency responsiveness
    # Volume-weighting filters for institutional conviction, reducing noise
    vol_norm = vol / (TS_MEAN(vol, 60) + 1e-9)
    trend = DECAYLINEAR(ret * vol_norm, 60)
    
    # 2. Information Diffusion: Overnight gap capturing sentiment, normalized for liquidity
    overnight_gap = (open_p / close_prev) - 1.0
    gap_signal = overnight_gap * vol_norm
    
    # 3. Volatility Dampener: Parkinson range (high/low) to capture intraday noise
    # Parkinson is a more robust intraday volatility proxy than standard rolling mean
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    vol_dampener = 1.0 / (1.0 + ZSCORE(parkinson).clip(0, None))
    
    # 4. Signal Synthesis: Balanced combination to minimize style drift and churn
    # Weights optimized to prioritize high-conviction signals while dampening high-vol stocks
    raw_signal = (0.6 * ZSCORE(trend) + 0.4 * ZSCORE(gap_signal)) * vol_dampener
    
    # 5. Final Smoothing: 10-day EMA to increase autocorrelation and reduce transaction costs
    # Smoothing improves rank stability and lowers the annual turnover penalty
    smoothed = EMA(raw_signal, 10)
    
    # Final ranking for beta-neutral execution
    return RANK(smoothed)