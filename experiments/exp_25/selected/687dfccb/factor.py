from __future__ import annotations
import numpy as np
import pandas as pd
from helper import TS_MEAN, ZSCORE, SIGN, LOG

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing, liquidity, and context for microstructure modeling
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = c.shift(1)
    vwap = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    
    # Intraday pressure: deviation of close from vwap, normalized by price
    # This captures liquidity imbalances occurring throughout the trading session
    intraday_pressure = (c - vwap) / (c + 1e-9)
    
    # Overnight gap: returns from previous close to current open
    # Captures the overnight information reaction orthogonal to the intraday trend
    overnight_gap = (o - prev_c) / (prev_c + 1e-9)
    
    # Aggregate microstructure signals: weight by turnover to focus on liquid, high-conviction moves
    # Combining both components reduces the reliance on a single price-volume axis
    raw_combined = (intraday_pressure + overnight_gap) * turnover
    
    # Apply non-linear dampening to prevent outliers from dominating the cross-section
    # SIGN(x)*LOG(ABS(x)+1) keeps the sign information while compressing extreme values
    dampened = SIGN(raw_combined) * LOG(np.abs(raw_combined) + 1.0)
    
    # Smooth using 20-day mean to maintain information horizon while filtering daily noise
    smoothed = TS_MEAN(dampened, 20)
    
    # Final cross-sectional normalization to ensure the signal is stationary
    # ZSCORE forces the factor to occupy the same distribution every bar
    return ZSCORE(smoothed)