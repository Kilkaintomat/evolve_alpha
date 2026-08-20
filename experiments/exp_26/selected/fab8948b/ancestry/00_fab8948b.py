from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, ZSCORE, SHIFT, RANK, RSQUARE_T, TS_STD, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core features for vectorized processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Microstructure: Combined overnight gap and intraday price pressure
    # These capture short-term alpha distinct from daily momentum
    gap = (o / SHIFT(c, 1)) - 1.0
    intraday = (c / (vwap + 1e-12)) - 1.0
    
    # 2. Abnormal Volume: Normalized liquidity intensity
    # Helps filter price movements that lack significant volume support
    avg_vol = EMA(v, 60)
    abnormal_vol = v / (avg_vol + 1e-12)
    
    # 3. Macro Regime Filter: Correlation to USDRUB
    # Filters out stocks that have extreme sensitivities during FX volatility
    macro_sensitivity = CORR(ret, usdrub, 120)
    
    # 4. Composite raw alpha combining structural microstructure terms
    # Weighted to emphasize gap and abnormal volume stability
    raw_alpha = (gap * 0.5 + intraday * 0.3) * abnormal_vol * (1.0 - ZSCORE(macro_sensitivity.abs()))
    
    # 5. Volatility-Normalized Smoothing
    # Replaced high-turnover penalty with 20-day decay to stabilize rank execution
    smoothed = EMA(raw_alpha, 20)
    vol_norm = TS_STD(raw_alpha, 60) + 1e-12
    
    # 6. Final signal construction
    # ZSCORE ensures stability and RANK creates a cross-sectional distribution
    z_signal = ZSCORE(smoothed / vol_norm)
    return RANK(z_signal)