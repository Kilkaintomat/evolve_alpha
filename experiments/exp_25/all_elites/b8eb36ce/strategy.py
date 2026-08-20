from __future__ import annotations
import pandas as pd
import numpy as np
from helper import SHIFT, TS_STD, ZSCORE, RANK, EMA, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core data extraction
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['turnover'].unstack('secid')
    fx = panel['usdrub'].unstack('secid')

    # Parkinson range volatility: (ln(H/L)^2) / (4*ln(2))
    # Measure intraday volatility for stable information capture
    parkinson = np.square(np.log(h / l)) / (4 * np.log(2))
    
    # Macro-conditioned liquidity shock: correlation of volatility with FX shifts
    # This captures how sensitive a security is to structural FX-macro pressures
    macro_shock = TS_CORR(parkinson, fx, 30)
    
    # Intraday momentum-volatility interaction
    # Using rank-based scaling to normalize distributions and reduce outlier sensitivity
    momentum = RANK(c - SHIFT(c, 20))
    vol_intensity = RANK(parkinson) * RANK(v)
    
    # Combine components additively to prevent style bias
    # Applying 22-bar EMA as a low-pass filter to optimize signal turnover (~10x target)
    raw_signal = EMA(momentum * vol_intensity + macro_shock, 22)
    
    # Final cross-sectional normalization to ensure the ranking is robust to scale
    return ZSCORE(raw_signal)