from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, CORR, RANK, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core primitives for signal construction
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Liquidity-driven reversal: Corwin-Schultz proxy using high/low ratio
    # Capturing microstructure liquidity stress which often precedes reversals
    hl_ratio = (h / l).rolling(20).mean()
    liquidity_reversal = -1.0 * ZSCORE(hl_ratio)
    
    # 2. Institutional Trend Conviction: Correlation of returns and volume
    # Validating momentum with flow conviction over a 60-day horizon
    flow_proxy = CORR(ret, v, 60)
    
    # 3. Macro-conditioning: Interaction with USDRUB trend
    # Capturing regime-dependent alpha flips via currency sensitivity
    macro_trend = np.sign(usdrub.pct_change(60).rolling(60).mean())
    
    # 4. Composite Alpha Generation
    # Combining flow conviction with microstructure reversal, scaled by macro trend
    raw_signal = (flow_proxy + liquidity_reversal) * macro_trend
    
    # 5. Temporal Smoothing: Adjusted 60-day horizon to balance churn and signal decay
    # Faster adaptation compared to the 120-day parent implementation
    smoothed_alpha = EMA(raw_signal, 60)
    
    # 6. Final cross-sectional rank: Ensure stationarity for beta-neutral projection
    # RANK ensures signal is robust to cross-sectional outliers and distribution shifts
    return RANK(smoothed_alpha)