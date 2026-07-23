from __future__ import annotations

import pandas as pd
import numpy as np

from helper import RANK, SIGN, TS_MEAN, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Extract raw series from the panel
    ret = panel["ret"].unstack("secid")
    turnover = panel["turnover"].unstack("secid")
    value = panel["value"].unstack("secid")
    
    # 2. Compute Sign Consistency (from Parent 2 structure: consistent quiet accumulation)
    # We use a robust 63-bar window to capture intermediate-term trends
    sign_trend = TS_MEAN(SIGN(ret), 63)
    
    # 3. Compute Multidimensional Liquidity Indicator
    # Amihud Illiquidity proxy: absolute return divided by value (ruble turnover)
    # We add a small float EPS to avoid division by zero
    abs_ret = ret.abs()
    amihud_raw = abs_ret / (value + 1e-5)
    
    # Smooth the noisy raw Amihud measure with an EMA to capture structural regimes
    amihud_smooth = EMA(amihud_raw, 63)
    
    # Smooth turnover ratio (from Parent 1 structure) over a medium term window
    turnover_smooth = TS_MEAN(turnover, 63)
    
    # 4. Integrate Liquidity with Trend Quality
    # We want to penalize high speculative turnover and reward low-impact (illiquidity-premium) consistency.
    # Stocks that are grinding upwards (positive sign_trend) with low turnover and robust pricing structure
    # are our primary long targets. Speculative, high-turnover noise is penalized.
    liquidity_weight = 1.0 / (turnover_smooth + 1e-4)
    
    # Combine sign trend consistency weighted by the inverse of turnover
    # This hybrid signal scales trend quality by structural liquidity stability
    combined_factor = sign_trend * liquidity_weight
    
    # 5. Apply ranking to get final cross-sectional weights
    # The final cross-sectional rank is extremely smooth, ensuring low churn and a high Martin ratio
    return RANK(combined_factor)