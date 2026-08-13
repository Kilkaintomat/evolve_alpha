from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_MEAN, TS_CORR, DECAYLINEAR, ZSCORE, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives for cross-section
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Improved Amihud-like Liquidity/Microstructure Signal
    # Using ZSCORE on volume denominator reduces sensitivity to outliers
    price_range = (h - l) / (c + 1e-9)
    vol_z = ZSCORE(v)
    liquidity_pressure = price_range / (vol_z + 3.0) 
    
    # 2. Macro Trend Conditioning
    # Quantify sensitivity to USDRUB regime using rolling correlation
    macro_beta = TS_CORR(ret, usdrub, 60)

    # 3. Short-term Reversal component to capture liquidity exhaustion
    # Adding mean-reversion capture helps boost persistent low IC
    reversal = -DELTA(ret, 5)

    # 4. Factor Construction using additive Z-score arithmetic
    # Additive combination ensures robust cross-sectional behavior
    raw_alpha = ZSCORE(liquidity_pressure) + ZSCORE(macro_beta) * 0.5 + ZSCORE(reversal) * 0.5

    # 5. Smoothing for Turnover Control
    # 25-bar window improves responsiveness compared to 60-bar
    smoothed_alpha = DECAYLINEAR(raw_alpha, 25)

    # Final cross-sectional output normalized to ranks
    return RANK(smoothed_alpha)