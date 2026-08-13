from __future__ import annotations
import pandas as pd
from helper import RANK, ZSCORE, DECAYLINEAR, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing components for intraday gap analysis
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # Calculate the intraday return proxy as (c/o - 1)
    intraday_ret = (c / o) - 1
    
    # Normalize by daily range to attenuate signals in high-volatility, low-information bars
    # Use 1e-6 to prevent division by zero; range normalization captures microstructure efficiency
    range_vol = (h / l) - 1 + 1e-6
    raw_signal = intraday_ret / range_vol
    
    # Macro-tilt: Multiply by USDRUB 20-bar trend to reduce style correlation with pure reversal signals
    # This forces the signal to adapt to broader FX-driven market regimes
    macro_trend = (usdrub / SHIFT(usdrub, 20)) - 1
    macro_tilted = raw_signal.multiply(macro_trend, axis=0)
    
    # Use DECAYLINEAR to smooth the daily signal, reducing churn compared to EMA
    # A 60-bar window helps capture structural persistence rather than daily noise
    smoothed = DECAYLINEAR(macro_tilted, 60)
    
    # Final cross-sectional rank and ZSCORE normalization
    # This ensures the signal is well-behaved for the beta-neutral book projection
    return ZSCORE(RANK(smoothed))