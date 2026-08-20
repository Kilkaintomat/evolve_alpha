from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_RANK, TS_CORR, TS_MEAN, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extracting necessary data and unstacking for cross-sectional operations
    o = panel['open'].unstack('secid')
    c = panel['close'].unstack('secid')
    lo = panel['low'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    val = panel['value'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    
    # 1. Abnormal volume for conviction filtering
    # Measures volume spikes relative to 60-day average to identify active regimes
    adv60 = TS_MEAN(vol, 60)
    abnormal_vol = vol / (adv60 + 1e-9)
    
    # 2. Refined price-volume interplay
    # Correlation between closer returns and volume, smoothed to capture persistent trends
    ret = c / c.shift(1) - 1.0
    conviction = TS_CORR(ret, vol, 20)
    
    # 3. Microstructure Reversal (Range-based)
    # Captures mean reversion by comparing price to VWAP, scaled by daily range
    micro_dist = (lo + o) / (2 * vw + 1e-9) - 1.0
    # Rank-based decay ensures the signal remains bounded and robust to outliers
    reversal_signal = TS_RANK(EMA(micro_dist, 20), 20)
    
    # 4. Composite Alpha Generation
    # Integrating conviction with microstructure signals using continuous weights
    # This combination avoids binary state logic, improving signal resolution
    raw_signal = (reversal_signal * 0.7) + (conviction * 0.3)
    
    # Apply conviction gating with abnormal volume
    final_signal = raw_signal * abnormal_vol
    
    # 5. Final Normalization
    # Returning ZSCORE maintains the cross-sectional ranking structure required by the harness
    return ZSCORE(EMA(final_signal, 20))