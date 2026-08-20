from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, TS_CORR, RANK, ZSCORE, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core data for cross-sectional operations
    o = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    lo = panel['low'].unstack('secid')
    hi = panel['high'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    c_lag = SHIFT(c, 1)

    # 1. Microstructure Alpha: Intraday pressure normalized by high-low range
    # Measures deviations from VWAP to identify potential mean reversion opportunities
    intraday_p = ((lo + o) - (2 * vw)) / (hi - lo + 1e-9)
    
    # 2. Volume-conditioned conviction signal
    # Uses correlation between returns and traded value to capture liquidity flow persistence
    # Rank-normalization limits the influence of outlier days in the volume data
    conviction = RANK(TS_CORR(ret, val, 60))
    
    # 3. Overnight Gap Component
    # Captures overnight news sentiment impact, focusing on the gap magnitude
    # RANK ensures this component is consistent with the other factors in the ensemble
    gap = RANK((o - c_lag) / (c_lag + 1e-9))
    
    # 4. Composite Alpha Generation
    # Combining components with weights favoring the conviction (volume-price) flow
    # Rank-based ensemble ensures all components are on the same scale for addition
    raw_signal = (0.3 * RANK(intraday_p)) + (0.5 * conviction) + (0.2 * gap)
    
    # 5. Signal Persistence
    # Applying DECAYLINEAR(60) to ensure signal stability and reduce turnover costs
    # A 60-day window emphasizes structural anomalies over intraday noise
    smoothed = DECAYLINEAR(raw_signal, 60)
    
    # 6. Final Cross-sectional Normalization
    # Returning ZSCORE maintains the cross-sectional ranking structure for the harness
    return ZSCORE(smoothed)