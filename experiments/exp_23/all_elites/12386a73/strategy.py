from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, ZSCORE, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and volume data from the panel to wide format
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    r = panel['ret'].unstack('secid')
    v = panel['value'].unstack('secid')
    usd = panel['usdrub'].unstack('secid')

    # Normalize intra-day price position into a 0-1 range
    # Use 1e-6 to avoid division by zero in flat ranges
    range_denom = (h - l) + 1e-6
    price_pos = (c - l) / range_denom

    # Amihud-style illiquidity proxy (absolute return / value)
    # This captures microstructure friction better than raw volume
    illiquidity = r.abs() / (v + 1e-6)
    
    # Liquidity-weighted price position; higher illiquidity amplifies the signal
    # We use a 20-day mean of illiquidity to reduce noise
    signal = price_pos * TS_MEAN(illiquidity, 20)

    # Apply longer DECAYLINEAR to smooth the factor and reduce churn
    # This helps in reducing turnover regularizer penalty
    smoothed_signal = DECAYLINEAR(signal, 40)

    # Macro trend conditioning: binary regime filter on 20-day FX trend
    # This ensures participation only when FX movement is directional
    usd_delta = usd - usd.shift(20)
    regime_filter = (usd_delta > 0).astype(float) - (usd_delta < 0).astype(float)
    
    # Final cross-sectional ZSCORE normalization ensures market neutrality
    # and that the signal is robust regardless of price scales
    final_factor = ZSCORE(smoothed_signal * regime_filter)
    
    return final_factor