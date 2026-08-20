from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, ZSCORE, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    close = panel['close'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    
    # 1. OBV-style Volume-Price Flow
    # Capture cumulative flow pressure using the sign of price change times volume
    # Scaling volume by 60-bar mean to normalize for liquidity variance
    price_dir = np.sign(ret)
    vol_norm = vol / vol.rolling(60).mean()
    obv_flow = price_dir * vol_norm
    
    # 2. Macro Conditioning: USDRUB Trend
    # Condition the signal by the current FX regime to improve macro-alignment
    # Using a 90-day window to avoid noise-driven flipping
    fx_change = usdrub - usdrub.shift(90)
    fx_regime = np.sign(fx_change)
    
    # 3. Composite Signal Construction
    # Interaction of flow pressure with macro trend creates a regime-aware signal
    raw_signal = obv_flow * fx_regime
    
    # 4. Turnover Optimization
    # Increase decay window to 90 bars to meet the turnover penalty requirements
    # and improve the Martin ratio of the resulting long-short book
    smoothed = DECAYLINEAR(raw_signal, 90)
    
    # Final cross-sectional ranking provides a stable input for the B2 book
    # ZSCORE ensures the signal maintains cross-sectional dispersion
    return ZSCORE(RANK(smoothed))