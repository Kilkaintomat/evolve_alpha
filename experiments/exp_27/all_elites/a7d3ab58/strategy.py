from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, TS_CORR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. Microstructure: Normalized Price-Volume correlation (60d window)
    # Captures liquidity demand-supply imbalances with better window alignment
    pv_corr = TS_CORR(RANK(vwap), RANK(vol), 60)
    
    # 2. Macro-Tilt: Interacting asset return with USDRUB trend
    # Captured via correlation between stock return and FX fluctuation
    # Provides exposure to regime-specific performance
    fx_beta = TS_CORR(ret, usdrub, 60)
    
    # 3. Liquidity Intensity: Volume vs Trend
    # Filter high turnover risk by isolating abnormal volume intensity
    vol_ma = TS_MEAN(vol, 60)
    vol_intensity = vol / (vol_ma + 1e-9)
    
    # 4. Composite Alpha Mechanism:
    # Use additive ZSCOREs to preserve magnitude without exponentiation-driven churn
    # Weight factors to emphasize macro-conditioned flow (fx_beta) and liquidity (pv_corr)
    raw_signal = ZSCORE(pv_corr) + ZSCORE(fx_beta) + ZSCORE(RANK(vol_intensity))
    
    # Final cross-sectional ranking provides a stable input
    # Result is rank-normalized for consistent beta-neutral book projection
    return RANK(raw_signal)