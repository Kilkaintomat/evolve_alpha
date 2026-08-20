from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, CORR, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and volume data to analyze microstructure flow
    close = panel['close'].unstack('secid')
    prev_close = close.shift(1)
    open_p = panel['open'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    
    # 1. Overnight Gap: capture microstructure microstructure frictions at market open
    gap = np.log(open_p / prev_close)
    
    # 2. Parkinson Volatility: robust measure of intraday dispersion
    # Using 10-day window to react faster to regime shifts
    log_range = (np.log(high / low)**2) / (4 * np.log(2))
    vol = log_range.rolling(10).mean().pow(0.5)
    
    # 3. Flow Proxy: Volume-price correlation
    # Measures active participation intensity relative to price direction
    # Using 20-day window to capture sustainable flow regimes
    ret = close.pct_change()
    flow = CORR(ret, volume, 20)
    
    # 4. Hybrid Signal Construction:
    # Combine the gap for directional information and flow for persistence
    # Scale by Parkinson volatility to normalize risk-adjusted information
    raw_signal = (flow + gap) / (vol + 1e-6)
    
    # 5. Dual-stage Smoothing:
    # Use 15-day EMA to provide responsiveness, then smooth again to lower turnover
    # This reduces signal churn observed in lineage (autocorr 0.990)
    smoothed = EMA(EMA(raw_signal, 15), 20)
    
    # 6. Final normalization:
    # ZSCORE for cross-sectional distribution stability for B2 projection
    return ZSCORE(smoothed)