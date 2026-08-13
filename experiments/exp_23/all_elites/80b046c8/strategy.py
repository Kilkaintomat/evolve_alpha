from __future__ import annotations
import pandas as pd
from helper import EMA, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core data for cross-sectional operations
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    # Using USDRUB as a signal conditioner to capture macro-regime sensitivity
    usdrub = panel['usdrub'].groupby(level='begin').first()
    
    # Calculate microstructure inefficiency: deviation of price from VWAP
    # This captures short-term microstructure pressure (slippage/liquidity dynamics)
    vwap_dev = (c / vwap) - 1.0
    
    # Macro-conditioning: multiply by the sign/magnitude of FX trends to adjust for ruble volatility
    # We use a 20-bar decay linear trend for the FX regressor to keep it smoothed
    fx_trend = DECAYLINEAR(usdrub.pct_change().rolling(20).mean(), 20)
    
    # Combine microstructure signal with macro-trend filter
    # The multiplication allows the factor to be regime-sensitive
    raw_factor = vwap_dev.mul(fx_trend, axis=0)
    
    # Smooth the factor output with an EMA to reduce turnover and increase signal persistence
    # Alpha set to 0.1 for high inertia (low churn), targeting autocorr > 0.9
    smoothed_factor = EMA(raw_factor, 20)
    
    return smoothed_factor