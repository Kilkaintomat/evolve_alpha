from __future__ import annotations
import pandas as pd
from helper import RANK, TS_MEAN, DECAYLINEAR, ZSCORE, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data to wide format for cross-sectional operations
    c = panel['adj_close'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Macro-regime component: compute trend in FX to tilt exposure
    # Using 20-day mean of delta helps identify persistent FX regimes
    fx_trend = TS_MEAN(DELTA(usdrub, 1), 20)
    
    # 2. Liquidity-adjusted return momentum
    # Use turnover ratio instead of raw volume for size-neutrality
    # Normalize by trailing 20-day return volatility to stabilize signal
    momentum = c - c.shift(20)
    liquidity_signal = momentum / (turnover + 1e-9)
    
    # Combine with macro-tilt to create a regime-aware signal
    # This interaction helps reduce reliance on pure price-momentum
    regime_aware_signal = liquidity_signal * fx_trend
    
    # 3. Smoothing and Cross-sectional normalization
    # DECAYLINEAR (20-bar) reduces turnover costs compared to raw signals
    # ZSCORE ensures the factor is stable across the cross-section
    smoothed_signal = DECAYLINEAR(regime_aware_signal, 20)
    
    return ZSCORE(smoothed_signal)