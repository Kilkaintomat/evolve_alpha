from __future__ import annotations
import pandas as pd
import numpy as np
from helper import SHIFT, ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing, volume, and macro context for the mechanism
    c = panel['close'].unstack('secid')
    v = panel['turnover'].unstack('secid')
    fx = panel['usdrub'].unstack('secid')  # Macro context: exchange rate

    # Calculate volume-weighted price trend over a 60-day window
    # EWM(adjust=False) provides a stable, long-memory signal for momentum
    # This reduces signal churn compared to raw 7-day windows
    price_ret = (c - SHIFT(c, 1)) / SHIFT(c, 1)
    vw_trend = EMA(price_ret * v, 60)

    # Calculate regime-aware multiplier using USDRUB trend
    # USDRUB is common across names, acting as a structural filter
    fx_trend = (fx - SHIFT(fx, 60)) / SHIFT(fx, 60)
    
    # Interaction: scale the volume-weighted trend by the macro environment
    # This aligns the factor with regime-sensitive risk premia
    macro_signal = vw_trend * fx_trend

    # Add a cross-sectional ZSCORE to ensure the ranking is robust to outliers
    # and that the factor is normalized across the cross-section per bar
    return ZSCORE(macro_signal)