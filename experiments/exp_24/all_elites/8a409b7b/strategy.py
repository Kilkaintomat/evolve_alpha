from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_STD, DECAYLINEAR, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract input fields unstacked for cross-sectional processing
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    fx = panel['usdrub'].unstack('secid')
    
    # Calculate Parkinson Range Volatility to capture intraday noise variance
    # Range log-squared is a better proxy for underlying volatility than close-based STD
    parkinson_vol = (np.log(h / lo) ** 2) / (4 * np.log(2))
    smooth_vol = DECAYLINEAR(parkinson_vol, 20)
    
    # Compute microstructure liquidity pressure: (close relative to high-low range) * volume
    # Normalize by volume-adjusted volatility to dampen noise in illiquid names
    micro_signal = (((c - lo) - (h - c)) / (h - lo + 1e-12)) * v
    vol_scaled_signal = micro_signal / (smooth_vol + 1e-12)
    
    # Introduce macro-conditioning through interaction with FX shocks
    # FX trend impacts liquidity and risk premiums in the Russian market
    fx_shock = (fx - SHIFT(fx, 5)) / (SHIFT(fx, 5) + 1e-12)
    factor = vol_scaled_signal * fx_shock
    
    # Apply cross-sectional rank for stability in a long-only book
    # Final smoothing via DECAYLINEAR reduces high-frequency churn and regularizer costs
    return DECAYLINEAR(RANK(factor), 40)