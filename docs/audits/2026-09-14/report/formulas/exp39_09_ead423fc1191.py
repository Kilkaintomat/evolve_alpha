from __future__ import annotations

import pandas as pd
import numpy as np
from helper import *

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking raw data fields to wide (begin x secid) format
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    # Using 'value' (ruble turnover) instead of 'volume' for better cross-sectional stability
    val = panel["value"].unstack("secid")
    
    # Window settings based on ic_decay_horizon_raw (approx 33 bars)
    # 30 bars corresponds to roughly 3 trading days on MOEX hourly grid
    lookback = 30
    
    # Calculate the price range delta relative to the price range 'lookback' bars ago
    # This captures the expansion/contraction of volatility regimes
    mid_price = (h + l) / 2
    past_mid = (SHIFT(h, lookback) + SHIFT(l, lookback)) / 2
    range_delta = mid_price - past_mid
    
    # Weight the price change by the intra-bar range and divide by liquidity (value)
    # This mechanism identifies conviction behind price movements
    # We replace 0 with NaN in the denominator to avoid infinity
    inner_signal = (range_delta * (h - l)) / val.replace(0.0, np.nan)
    
    # Apply cross-sectional RANK to the raw component to fix [normalization_bias]
    # This ensures the smoothing operator acts on scale-invariant relative scores
    ranked_inner = RANK(inner_signal)
    
    # Dampen extreme ranks using SIGNEDPOWER to improve RankIC consistency
    dampened_inner = SIGNEDPOWER(ranked_inner, 0.5)
    
    # Apply EMA smoothing to reduce turnover as suggested in [turnover_reduction]
    # A span of 40 bars (4 trading days) provides a balance between reactivity and stability
    smoothed_factor = EMA(dampened_inner, span=40)
    
    # Final cross-sectional RANK ensures the output is ready for B2 tail-membership selection
    return RANK(smoothed_factor)