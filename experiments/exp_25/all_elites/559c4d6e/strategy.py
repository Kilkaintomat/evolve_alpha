from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, TS_MEAN, EMA, TS_CORR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core price and context data extraction
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['turnover'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    cp = c.shift(1)

    # 1. Volatility-weighted overnight gap to measure diffusion
    # Scaling by TS_STD incorporates market uncertainty
    vol_scale = TS_STD(ret, 20)
    gap = (o / (cp + 1e-9) - 1.0) * vol_scale
    norm_gap = ZSCORE(gap)

    # 2. Amihud-inspired price-VWAP liquidity pressure
    # Captures institutional footprint left after liquidity depletion
    price_pressure = (c / (vwap + 1e-9)) - 1.0
    
    # 3. Macro-Conditioned Tilt
    # Adding correlation to USDRUB to diversify away from pure microstructure
    macro_tilt = TS_CORR(ret, usdrub, 60)

    # 4. Fusion of alpha sources
    # Using ZSCORE for each component maintains structural orthogonality
    # Clipping abnormal volume prevents outliers from dominating the rank
    avg_vol = TS_MEAN(v, 60)
    abnormal_vol = (v / (avg_vol + 1e-9)).clip(0, 5.0)
    
    alpha_raw = norm_gap + 0.8 * ZSCORE(price_pressure) + 0.3 * ZSCORE(macro_tilt) + 0.4 * ZSCORE(abnormal_vol)

    # 5. Smoothing with 60-bar EMA to optimize turnover
    # Increased window reduces signal churn and turnover-related penalty (0.160 -> lower)
    smoothed_alpha = EMA(alpha_raw, 60)

    # 6. Final cross-sectional ranking
    # RANK ensures robustness against extreme volatility regime shifts
    return RANK(smoothed_alpha)