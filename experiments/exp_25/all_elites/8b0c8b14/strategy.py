from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, TS_MEAN, TS_CORR, EMA, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract primitives
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    ruonia = panel['ruonia'].unstack('secid')
    
    # 1. Microstructure: Price-VWAP divergence captures exhaustion
    divergence = (close / (vwap + 1e-9)) - 1.0
    
    # 2. Mean Reversion: Price deviation from 20-day mean
    mean_20 = TS_MEAN(close, 20)
    rev = -1.0 * ZSCORE(close / (mean_20 + 1e-9) - 1.0)
    
    # 3. Liquidity/Volume: Cross-sectional relative volume rank
    # Replaced log-ratio with cross-sectional rank for better robustness
    rel_vol = RANK(volume)
    
    # 4. Macro-tilt: Correlation to RUONIA (rate regimes)
    # Provides sensitivity to macro-trends unaffected by pure equity factors
    macro_tilt = TS_CORR(ret, ruonia, 60)
    
    # 5. Composite signal: Combine divergence, reversion, and macro context
    # Signal is weighted to maintain cross-sectional consistency
    raw_alpha = (divergence + rev) * rel_vol * macro_tilt
    
    # 6. Smoothing: 150-bar EMA to align with 126-bar blocks
    # Reduces signal churn and turnover penalty significantly
    smoothed_alpha = EMA(raw_alpha, 150)

    # Final cross-sectional ranking
    return RANK(smoothed_alpha)