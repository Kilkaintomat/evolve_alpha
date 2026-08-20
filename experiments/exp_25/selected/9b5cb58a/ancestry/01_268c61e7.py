from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and liquidity metrics for illiquidity measure
    # Using turnover (volume/shares) and absolute returns as standard inputs
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    fx = panel['usdrub'].unstack('secid')
    
    # Amihud illiquidity: absolute return / ruble turnover
    # This captures the price impact per unit of liquidity, a structural friction measure
    # Median liquidity over 30 days provides stable regime estimation
    iliq = TS_MEAN(abs(ret) / (val + 1e-9), 30)
    
    # Macro-conditioning: scale illiquidity by the 30-day FX trend
    # High illiquidity in a weakening FX context (rising USDRUB) often signals risk aversion
    fx_trend = fx / TS_MEAN(fx, 30)
    
    # Calculate raw signal: combine illiquidity with macro-sensitivity
    # Use ZSCORE to keep the signal continuous and rank-invariant
    raw_signal = ZSCORE(iliq * fx_trend)
    
    # Apply EMA smoothing to reduce daily noise and portfolio turnover
    # 20-bar window acts as a low-pass filter to improve signal persistence
    smoothed = EMA(raw_signal, 20)
    
    # Return ZSCORE to ensure a robust cross-sectional ordering
    return ZSCORE(smoothed)