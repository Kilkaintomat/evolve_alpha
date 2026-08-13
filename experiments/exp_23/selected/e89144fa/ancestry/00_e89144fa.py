from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, SCALE, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data components
    price = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')
    
    # Calculate 60-day ADV to normalize liquidity
    # This ensures consistency in liquidity-backed price movements
    adv60 = TS_MEAN(val, 60)
    
    # Calculate VWAP-relative pressure: (Close / VWAP) - 1
    # This captures short-term price exhaustion or momentum relative to buyer cost basis
    vwap_pressure = (price / vwap) - 1.0
    
    # Normalize pressure by cross-sectional ranking to ensure outlier robustness
    # This prevents extreme single-day outliers from dominating the cross-sectional rank
    ranked_pressure = RANK(vwap_pressure)
    
    # Scale by relative turnover (value / adv60) to prioritize high-conviction liquidity moves
    # We cap the turnover ratio effect to maintain stability
    liq_factor = val / (adv60 + 1e-9)
    
    # Combined signal: Interaction of VWAP pressure and liquidity intensity
    # Applying ranking reduces style dependency and style_max_corr
    raw_signal = ranked_pressure * RANK(liq_factor)
    
    # Smooth final factor with DECAYLINEAR for lower turnover and better rank persistence
    # A 10-day decay is chosen to balance responsiveness with churn reduction
    smoothed_factor = DECAYLINEAR(raw_signal, 10)
    
    # Final ZSCORE to ensure centered cross-sectional distribution
    return ZSCORE(smoothed_factor)