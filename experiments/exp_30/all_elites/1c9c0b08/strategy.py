from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking relevant columns for cross-sectional operations
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    op = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    # Using shift to get previous close for overnight gap calculation
    prev_c = c.shift(1)
    
    # Amihud illiquidity: abs(return) / value traded
    # This measures price impact per unit of volume
    amihud = ret.abs() / (val.replace(0, 1e-6) + 1e-6)
    
    # Overnight gap calculation (open/prev_close - 1)
    # This captures overnight structural noise or news-driven movement
    gap = (op / prev_c.replace(0, 1e-6)) - 1
    
    # Combined signal: liquidity friction relative to overnight gap direction
    # We want to bet against overnight gaps in illiquid names as a reversal signal
    raw_signal = -1.0 * amihud * gap
    
    # Smoothing the signal using DECAYLINEAR over 60 bars
    # This significantly reduces turnover relative to the raw signal
    smoothed_signal = DECAYLINEAR(raw_signal, 60)
    
    # Final output is ZSCORE-normalized across the cross-section
    # to ensure stable ranking for the long-only book
    return ZSCORE(smoothed_signal)