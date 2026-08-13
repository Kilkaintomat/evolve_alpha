from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_MAX, TS_MIN, TS_CORR, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract prices for infrastructure calculation
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    
    # Calculate Corwin-Schultz spread proxy: uses log-high/low ratios to infer bid-ask spread
    # This captures microstructure friction more robustly than raw volume
    h_lo = (np.log(h / lo))**2
    h_lo_2 = (np.log(h.shift(1) / lo.shift(1)))**2
    spread_proxy = EMA(h_lo, 2) + EMA(h_lo_2, 2)
    
    # Calculate price channel position for trend identification
    # Using a 12-day window to maintain responsiveness
    rng = (TS_MAX(h, 12) - TS_MIN(lo, 12)).replace(0.0, np.nan)
    pos = (c - TS_MIN(lo, 12)) / rng
    
    # Raw signal: interaction between spread (liquidity risk) and price position (trend)
    # We inverse the rank to favor lower spread/better position
    raw_signal = -1.0 * TS_CORR(RANK(pos), RANK(spread_proxy), 6)
    
    # Apply EMA signal decay with 10-bar window to reduce turnover
    # Improved responsiveness from 20-bar to 10-bar as per lineage insights
    final_factor = EMA(raw_signal, 10)
    
    return final_factor