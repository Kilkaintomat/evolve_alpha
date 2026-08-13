from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, TS_MEAN, EMA, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core price and volume data
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['turnover'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    cp = c.shift(1)

    # 1. Microstructure: Normalized overnight gap for info diffusion
    gap = (o / (cp + 1e-9)) - 1.0
    
    # 2. Liquidity: Amihud-style price divergence scaled by turnover volume
    # Use abnormal volume (clamped at 5.0) to focus on liquidity shocks
    price_pressure = (c / (vwap + 1e-9)) - 1.0
    avg_vol = TS_MEAN(v, 60)
    abnormal_vol = (v / (avg_vol + 1e-9)).clip(0, 5.0)
    
    # 3. Non-linear interaction: Pressure * Volume
    # Captures liquidity exhaustion when high volume confirms price divergence
    liquidity_alpha = price_pressure * abnormal_vol
    
    # 4. Macro-tilt: Sensitivity to USDRUB to diversify away from pure micro
    # Using 60-day rolling correlation to capture regime-dependent macro effects
    macro_tilt = TS_CORR(ret, usdrub, 60)
    
    # 5. Fusion: Combined rank-friendly signal
    # We combine via ZSCORE to keep scales comparable but rely on the interaction term
    alpha_raw = ZSCORE(gap) + 0.5 * ZSCORE(liquidity_alpha) + 0.5 * ZSCORE(macro_tilt)

    # 6. Smoothing: Increase EMA window to 90 to reduce rank churn
    # A 90-bar window aligns with slow-signal targets for lower turnover costs
    smoothed_alpha = EMA(alpha_raw, 90)

    # Final cross-sectional ranking
    return RANK(smoothed_alpha)