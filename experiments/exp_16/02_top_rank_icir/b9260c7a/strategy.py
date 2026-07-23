from __future__ import annotations
import pandas as pd
import numpy as np
from helper import REGBETA, EMA, ZSCORE, SLOPE_T, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract relevant fields to wide format (begin x secid)
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Idiosyncratic momentum: residualize returns vs market
    # Uses 90-bar window to identify persistent, slow-moving firm-specific alpha
    beta = REGBETA(ret, mkt_ret, 90)
    resid_ret = ret - beta.shift(1) * mkt_ret
    
    # 2. Volume-weighted returns: filter trend conviction using volume consistency
    # This ensures momentum signals are backed by relative attention
    vol_norm = turnover / EMA(turnover, 90)
    mom_factor = resid_ret * vol_norm
    
    # 3. Macro-regime conditioning: continuous USDRUB trend ZSCORE
    # Scales exposure based on FX regime strength; ZSCORE prevents abrupt threshold flips
    usdrub_trend = (usdrub / usdrub.shift(60) - 1.0).fillna(0)
    macro_tilt = ZSCORE(usdrub_trend)
    
    # 4. Trend Quality: SLOPE/STD ratio acts as a path-quality filter
    # Favors stable, consistent trends over volatile or erratic price paths
    trend_conviction = SLOPE_T(resid_ret, 60) / (TS_STD(resid_ret, 60) + 1e-12)
    
    # 5. Ensemble Signal: Combine idiosyncratic momentum, quality, and macro-tilt
    # The macro_tilt dynamically modulates the signal intensity per regime
    raw_signal = mom_factor * trend_conviction * macro_tilt
    
    # 6. Temporal smoothing: EMA(90) provides responsiveness while keeping turnover capped
    # 90 bars is the 'sweet spot' for persistent trends in the current MOEX environment
    smoothed_signal = EMA(raw_signal, 90)
    
    # 7. Final cross-sectional normalization for rank-based long-short construction
    return ZSCORE(smoothed_signal)