from __future__ import annotations

import pandas as pd
import numpy as np
from helper import *

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primary data fields to wide (begin x secid) format
    # Using adj_close for returns and close for levels
    c = panel["close"].unstack("secid")
    ac = panel["adj_close"].unstack("secid")
    v = panel["volume"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    
    # Set lookback window to 120 bars (approx 12 trading days)
    # This captures medium-term dynamics better than the parent's 300 bars
    window = 120
    
    # Calculate a 5-bar (half-day) directional indicator
    # Using a shorter lag allows the factor to catch intraday momentum shifts
    lag = 5
    up = (ac > SHIFT(ac, lag)).astype(float)
    dn = (ac < SHIFT(ac, lag)).astype(float)
    
    # Normalize volume cross-sectionally to identify liquidity conviction
    # RANK() prevents outliers from dominating as per the scaling_optimization insight
    rel_vol = RANK(v / TS_MEAN(v, window))
    
    # Volatility normalization: adjust signals by trailing return dispersion
    # This penalizes noisy, high-volatility bars where direction is less reliable
    vol = TS_STD(ret, window)
    vol_adj_dir = (up - dn) / (vol + 1e-6)
    
    # Weight the directional conviction by liquidity participation (rel_vol)
    weighted_signal = vol_adj_dir * rel_vol
    
    # Apply a trailing mean to extract the persistent trend component
    # TS_MEAN over the window smooths the hourly noise
    raw_factor = TS_MEAN(weighted_signal, window)
    
    # Final cross-sectional normalization
    # RANK() is critical for stability in the B2 execution model (top/bottom 3 members)
    return RANK(raw_factor)