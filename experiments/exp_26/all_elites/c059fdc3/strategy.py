from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, ZSCORE, SHIFT, TS_STD, SIGNEDPOWER, SLOPE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core data for cross-sectional operations
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    
    # 1. Microstructure Pressure: Divergence of Close from VWAP
    # Captured as a mean-reversion signal normalized by liquidity
    raw_pressure = (c - vwap) / (c + 1e-9)
    pressure = SIGNEDPOWER(ZSCORE(raw_pressure), 0.5)

    # 2. Liquidity-weighted Momentum: Captures institutional flow persistence
    # Use a 30-day window to balance trend capture and signal churn
    vw_trend = EMA(ret * vol, 30) / (EMA(vol, 30) + 1e-9)

    # 3. Path Quality: Parkinson range volatility filter
    # High-range volatility indicates noisy price action; we use this to dampen noisy regimes
    parkinson = (high / low).apply(np.log).pow(2).rolling(20).mean().pow(0.5)
    
    # 4. Composite signal construction: Trend - Mean Reversion
    # Inverted sign based on RankICIR analysis to better match performance decay
    # Weights balanced based on historical contribution to fitness_core
    raw_factor = -(0.5 * pressure) + (0.5 * ZSCORE(vw_trend)) 
    
    # 5. Volatility Normalization: Dampen high-noise assets
    # Using Parkinson vol to scale down signal magnitude during high-volatility regimes
    normalized_factor = raw_factor / (parkinson + 1e-9)
    
    # 6. Signal Smoothing: Increased span to 40 for persistence
    # This directly addresses the turnover_reg penalty observed in lineage metrics
    # and reduces the high signal churn observed in previous iterations
    smoothed = EMA(normalized_factor, span=40)

    # 7. Final cross-sectional normalization
    # Crucial for the Beta-Neutral (B2) projection process
    return ZSCORE(smoothed)