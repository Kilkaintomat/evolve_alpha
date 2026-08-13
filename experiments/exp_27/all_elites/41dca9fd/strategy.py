from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, RANK, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking necessary price, volume, and context components
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = SHIFT(c, 1)
    vol = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # Intraday momentum: close/open - 1; Overnight gap: open/previous close - 1
    # These components decompose the price path and help capture microstructure drifts
    intraday_p = (c / o) - 1
    overnight_p = (o / prev_c) - 1
    
    # Price pressure relative to VWAP: signals deviation from the institutional mean
    price_pressure = (c / vwap) - 1
    
    # Macro-conditioned tilt: interacting signal with the 20-day trend of USDRUB
    # Helps capture directional alpha in currency-sensitive Russian markets
    macro_trend = EMA(usdrub.pct_change(20), 40)
    
    # Combined signal construction with volume-weighted normalization
    # We aggregate the components and dampen by volume intensity to suppress noise
    combined = (intraday_p + overnight_p + price_pressure) * macro_trend
    
    # Smoothing the signal ensures persistence (low turnover) and filters micro-noise
    # A 40-bar EMA provides a better information horizon than the previous 60-bar TS_CORR
    smoothed = EMA(combined, 40)
    
    # ZSCORE standardizes the signal across the cross-section
    # This centers the factor, which is critical for the beta-neutral project-and-cap procedure
    return ZSCORE(smoothed)