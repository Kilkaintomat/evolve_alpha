from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core primitives for daily processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    close_prev = close.shift(1)
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Long-term Trend Momentum: 120-day decay for stable persistence
    # Volume-weighting captures high-conviction institutional flow
    vol_norm = vol / (TS_MEAN(vol, 60) + 1e-9)
    trend = DECAYLINEAR(ret * vol_norm, 120)
    
    # 2. Volume-Weighted Overnight Gap: Capture sentiment shift
    # Incorporate relative volume to ensure the gap reflects genuine liquidity flow
    overnight_gap = (open_p / close_prev) - 1.0
    gap_signal = overnight_gap * vol_norm
    
    # 3. Cross-sectional Volatility Dampener
    # Replace heuristic power-gate with ZSCORE of 60-day rolling volatility
    # This stabilizes the signal by reducing exposure to idiosyncratic high-vol names
    vol_raw = (panel['high'].unstack('secid') / panel['low'].unstack('secid') - 1.0).rolling(60).mean()
    vol_dampener = 1.0 / (1.0 + ZSCORE(vol_raw).clip(0, None))
    
    # 4. Signal Synthesis: Balanced combination to minimize style drift
    # Trend momentum (0.7) and Gap signal (0.3) provide a dual-horizon alpha
    raw_signal = (0.7 * ZSCORE(trend) + 0.3 * ZSCORE(gap_signal)) * vol_dampener
    
    # 5. Final Ranking for Beta-Neutral book execution
    # Cross-sectional RANK ensures stable weights and uniform distribution
    return RANK(raw_signal)