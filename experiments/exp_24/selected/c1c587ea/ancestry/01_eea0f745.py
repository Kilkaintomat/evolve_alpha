from __future__ import annotations
import pandas as pd
from helper import TS_MAX, TS_MIN, ZSCORE, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core price components
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    fx = panel['usdrub'].unstack('secid')
    
    # Calculate FX trend component for macro-conditional tilt
    fx_ret = fx.pct_change(1)
    
    # Normalize range using a 20-day window to capture price-range anomalies
    # (c - low) / (high - low) is a classic stochastic oscillator core
    range_osc = (c - TS_MIN(l, 20)) / (TS_MAX(h, 20) - TS_MIN(l, 20) + 1e-9)
    
    # Apply macro-beta residualization to isolate stock-specific price pressure
    # This forces the factor to look for residuals rather than macro proxy moves
    macro_beta = REGBETA(range_osc, fx_ret, 60)
    resid = range_osc - macro_beta.shift(1) * fx_ret
    
    # Apply cross-sectional ZSCORE to normalize the distribution per bar
    # This prevents extreme volatility in one stock from dominating the ranking
    return ZSCORE(resid)