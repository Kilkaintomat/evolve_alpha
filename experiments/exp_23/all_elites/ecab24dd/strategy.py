from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, RANK, TS_MEAN, SLOPE_T, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing, volume, and macro context for the alpha calculation
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    brent = panel['brent'].unstack('secid')
    
    # Calculate volume-weighted price trend to differentiate from pure price momentum
    # This addresses the high style correlation with existing momentum factors
    vw_price = (c * v) / v.rolling(20).mean()
    
    # Use a shorter window for trend slope to increase sensitivity to recent price shifts
    # SLOPE_T on the smoothed price captures short-term directional movement
    trend = SLOPE_T(TS_MEAN(vw_price, 5), 10)
    
    # Incorporate Brent price trend as a macro-conditioning factor
    # Multiplying by the macro trend captures regime-dependent performance
    macro_trend = (brent - SHIFT(brent, 20)) / SHIFT(brent, 20).abs()
    conditioned_trend = trend * macro_trend
    
    # Apply DECAYLINEAR to smooth the factor and reduce unnecessary churn
    # This balances the turnover regularizer (0.087 in the baseline variant)
    smoothed_factor = DECAYLINEAR(conditioned_trend, 40)
    
    # Final cross-sectional ranking to standardize for the long-only book
    return RANK(smoothed_factor)