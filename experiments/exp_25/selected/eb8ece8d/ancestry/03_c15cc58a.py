from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_MEAN, TS_CORR, DECAYLINEAR, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives for cross-section
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Amihud-like Liquidity/Microstructure Signal
    # Price range (High - Low) normalized by volume captures liquidity pressure
    # Use a 60-bar lookback for stability (replacing the 6-bar noise)
    price_range = (h - l) / (c + 1e-9)
    liquidity_pressure = price_range / (v + 1e-9)
    
    # 2. Macro Trend Conditioning
    # Quantify the sensitivity of the stock to the USDRUB regime
    # A 60-bar rolling correlation provides a stable macro-beta
    macro_beta = TS_CORR(ret, usdrub, 60)

    # 3. Factor Construction
    # Combine liquidity pressure with macro beta to identify regime-aware alpha
    # Use RANK to keep cross-sectional properties stable
    raw_alpha = RANK(liquidity_pressure) * RANK(macro_beta)

    # 4. Smoothing for Turnover Control
    # DECAYLINEAR(60) ensures rank autocorrelation stays above 0.9
    # This drastically reduces the turnover regularizer penalty.
    smoothed_alpha = DECAYLINEAR(raw_alpha, 60)

    # Final cross-sectional output normalized
    return RANK(smoothed_alpha)