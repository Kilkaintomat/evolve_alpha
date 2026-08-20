from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_MEAN, RSQUARE_T, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Fetch raw data components
    # Using adj_close for returns and value for microstructure analysis
    c = panel['adj_close'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = c.pct_change(fill_method=None)
    
    # 2. Amihud Illiquidity Proxy (Microstructure Mechanism)
    # Captures the price impact per ruble of turnover. High values suggest illiquidity,
    # which often correlates with long-term expected premiums for liquidity provision.
    # Using 60-day window to remain stable and tradeable.
    amihud = ret.abs() / (val + 1e-6)
    amihud_factor = TS_MEAN(amihud, 60)
    
    # 3. Path Quality Filter (Trend Consistency)
    # Use R-squared of price against time to isolate assets with consistent trends,
    # effectively suppressing noise-driven momentum in volatile or erratic names.
    # A 60-day window provides sufficient lookback for structure identification.
    trend_q = RSQUARE_T(c, 60)
    
    # 4. Mechanism Synthesis
    # Combine the microstructure illiquidity signal with the trend quality filter.
    # We prefer illiquid assets that also exhibit high trend consistency,
    # as this signal combination represents a unique style anchor relative to simple momentum.
    raw_signal = amihud_factor * trend_q
    
    # 5. Decay and Rank
    # Use DECAYLINEAR(40) to force signal persistence and reduce turnover, 
    # keeping the turnover regularizer low as requested.
    final_factor = DECAYLINEAR(raw_signal, 40)
    
    # Cross-sectional RANK ensures the factor is a valid long-only ranking,
    # enabling the harness to select the most liquid and consistent trend-followers.
    return RANK(final_factor)