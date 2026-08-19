from __future__ import annotations
import pandas as pd
from helper import ZSCORE, SHIFT, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking necessary price and liquidity metrics into wide format
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # Calculate components of microstructure reversal:
    # 1. Overnight gap: measures overnight sentiment (previous close to open)
    # 2. Intraday pressure: measures deviation from fair value (vwap)
    # Signs are flipped to capture mean-reversion (short-term reversal)
    prev_c = SHIFT(c, 1)
    overnight_ret = (o - prev_c) / prev_c
    intraday_pressure = (c - v) / v
    
    # Combine components with a mean-reverting bias
    raw_alpha = -(overnight_ret + intraday_pressure)
    
    # Liquidity filtering: scale by inverse volume to penalize noise in high-volume names
    # and prioritize genuine reversal signals in liquid names.
    # Using a small constant for stability.
    liquidity_filter = 1.0 / (val.rolling(5).mean() + 1e6)
    conditioned_alpha = raw_alpha * liquidity_filter
    
    # Smoothing with a short decay window (10 bars) to capture fast microstructure
    # components while reducing erratic signal flipping (turnover reduction).
    smoothed_alpha = DECAYLINEAR(conditioned_alpha, 10)
    
    # Cross-sectional normalization ensures the factor is relative
    # and well-distributed across the 50-name liquid universe.
    return ZSCORE(smoothed_alpha)