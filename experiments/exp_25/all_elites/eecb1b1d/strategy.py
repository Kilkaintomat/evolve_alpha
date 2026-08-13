from __future__ import annotations
import numpy as np
import pandas as pd
from helper import ZSCORE, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract panel data for cross-sectional operations
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # Calculate relative price pressure: close vs vwap
    # Deviation from vwap captures short-term microstructure drift
    price_pressure = (c - vwap) / vwap

    # Calculate volume-weighted abnormality to filter for liquidity pressure
    # High volume relative to moving average suggests exhaustion or accumulation
    vol_norm = vol / TS_MEAN(vol, 40)

    # Factor base: pressure weighted by abnormal volume liquidity
    # We use a 40-day window to reduce signal churn compared to the original 6-bar logic
    raw_signal = price_pressure * vol_norm
    
    # Macro regime filter: capture USDRUB trend direction
    # This modulates the signal based on the broader FX environment
    macro_trend = (usdrub - TS_MEAN(usdrub, 40)) / TS_MEAN(usdrub, 40)
    combined_signal = raw_signal * macro_trend

    # Cross-sectional normalization to ensure stable relative ranking
    # ZSCORE mitigates the impact of extreme outliers across the universe
    return ZSCORE(combined_signal)