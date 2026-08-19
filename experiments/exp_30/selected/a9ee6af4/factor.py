from __future__ import annotations
import pandas as pd
from helper import DECAYLINEAR, ZSCORE, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking to wide format for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    prev_c = c.shift(1)
    
    # 1. Amihud Illiquidity: capture liquidity risk premium (abs_ret / value)
    # Amihud is a classic proxy for illiquidity; higher values often imply higher future returns
    amihud = (ret.abs() / (val + 1e-6)).rolling(60).mean()
    
    # 2. Microstructure Pressure: capture close-to-vwap divergence
    # Difference between closing price and VWAP indicates potential liquidity exhaustion
    vw = panel['vwap'].unstack('secid')
    pressure = (c / (vw + 1e-9)) - 1.0
    
    # 3. Overnight Gap Reversal: capture mean reversion from overnight news
    # Overnight gap signal: O(t)/C(t-1) - 1
    gap = (o / (prev_c + 1e-9)) - 1.0
    
    # 4. Combine signals and normalize by volatility
    # Use 250-bar rolling standard deviation of returns as a systematic risk penalty
    vol_penalty = ret.rolling(250).std() + 1e-6
    
    # Raw alpha: Rank-based integration of reversal and liquidity signals
    # We subtract gap and pressure to exploit reversal tendencies
    raw_alpha = (-1 * RANK(gap)) + (-1 * RANK(pressure)) + RANK(amihud)
    
    # 5. Smoothing and Persistence
    # 250-bar DECAYLINEAR significantly reduces signal churn and turnover-related penalties
    smoothed_alpha = DECAYLINEAR(raw_alpha, 250)
    
    # Final ranking for stable cross-sectional execution
    return ZSCORE(smoothed_alpha)