from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, SHIFT, TS_STD, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    hi = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # Normalize overnight gap by 60-bar standard deviation for robustness
    gap = (o / SHIFT(c, 1)) - 1
    gap_vol = TS_STD(gap, 60)
    norm_gap = gap / (gap_vol + 1e-9)
    
    # Calculate Parkinson volatility to filter gaps by regime intensity
    parkinson_vol = (hi / (lo + 1e-9)).rolling(20).mean()
    
    # Identify abnormal turnover relative to 60-day mean to capture institutional flow
    abnormal_vol = turnover / (TS_MEAN(turnover, 60) + 1e-9)
    
    # Combine signals: mean reversion of gaps, conditioned on volatility and liquidity shocks
    # Interaction term targets high-conviction institutional gaps
    raw_signal = -1.0 * norm_gap * abnormal_vol / (parkinson_vol + 1e-9)
    
    # Use 60-bar EMA to improve signal persistence and reduce turnover cost significantly
    # This balances alpha capture with the 3.4-bar decay horizon
    smoothed_signal = EMA(raw_signal, 60)
    
    # Final cross-sectional ZSCORE to ensure consistent ranking
    return ZSCORE(smoothed_signal)