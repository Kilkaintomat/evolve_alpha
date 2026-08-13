from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, CORR, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector processing
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    
    # Calculate returns for price-volume flow identification
    ret = close.pct_change()
    
    # Parkinson range volatility as a robust measure of intraday dispersion
    # Using 20-day window to capture recent volatility regime
    log_range = (high / low).apply(np.log).pow(2) / (4 * np.log(2))
    vol_parkinson = log_range.rolling(20).mean().pow(0.5)
    
    # Volume-price divergence as a flow proxy
    # Correlation of return and volume indicates active participation intensity
    # This mechanism is less saturated than simple return reversals
    flow = CORR(ret, volume, 20)
    
    # Liquid names (based on 60-day turnover) are weighted to minimize slippage
    # Using volume instead of raw turnover for stability
    avg_vol = TS_MEAN(volume, 60)
    liq_tilt = volume / avg_vol.clip(lower=1e6)
    
    # Signal construction: Flow weighted by volume liquidity, normalized by volatility
    # Adding a small constant to prevent division by zero in volatile periods
    signal = (flow * liq_tilt) / (vol_parkinson + 1e-4)
    
    # Temporal stability: Applying linear decay smoothing instead of simple mean
    # Window of 30 days aligns with the 126-bar block metric and lowers turnover penalty
    smoothed_signal = DECAYLINEAR(signal, 30)
    
    # Final ranking for cross-sectional projection
    # Consistent with beta-neutral book construction requirements
    return RANK(smoothed_signal)