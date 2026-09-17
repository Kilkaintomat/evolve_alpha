from __future__ import annotations

import pandas as pd
import numpy as np
from helper import *

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking raw and adjusted price fields
    # Using adj_close for returns/linearity and raw h/l for spread calculation
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    v = panel["volume"].unstack("secid")
    ac = panel["adj_close"].unstack("secid")
    
    # Calculate a volatility-weighted price momentum
    # We use a 5-bar lag (half-day) instead of 10 to capture faster hourly reversals
    price_diff = ((h + l) / 2) - (SHIFT(h, 5) + SHIFT(l, 5)) / 2
    
    # Normalize volume by its recent 20-bar (2-day) average to avoid outlier sensitivity
    # This addresses the [volume_interaction] insight
    rel_vol = v / TS_MEAN(v, 20)
    
    # Measure the linearity of the recent price trend using RSQUARE_T from Parent 2
    # Shortened to 10 bars to match the 2-bar target horizon
    trend_quality = RSQUARE_T(ac, 10)
    
    # Core signal: Spread-based momentum weighted by relative volume and trend linearity
    # We use (h-l) as a volatility proxy and multiply by trend_quality to filter noise
    raw_signal = (price_diff * (h - l) * trend_quality) / rel_vol
    
    # Apply a 20-bar EMA for smoothing instead of the rigid SMA_CN(70)
    # This reduces autocorrelation while maintaining signal persistence
    smoothed_signal = EMA(raw_signal, 20)
    
    # Final cross-sectional ranking to ensure robustness and scale-independence
    # This addresses the [normalization_strategy] insight
    return RANK(smoothed_signal)