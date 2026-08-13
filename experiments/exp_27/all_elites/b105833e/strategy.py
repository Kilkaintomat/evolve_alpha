from __future__ import annotations
import numpy as np
import pandas as pd
from helper import RANK, ZSCORE, DECAYLINEAR, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    close = panel['close'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    
    # 1. Institutional Flow: OBV-style Volume-Price Flow
    # Using price-volume correlation to capture directional institutional intent
    vol_norm = vol / vol.rolling(60).mean()
    obv_flow = np.sign(ret) * vol_norm
    
    # 2. Institutional Efficiency: Close vs VWAP discrepancy
    # Measures if the price is being pushed away from the volume-weighted average
    # Decay-weighted to prioritize recent efficiency signals
    vwap_dev = DECAYLINEAR(close / vwap - 1, 20)
    
    # 3. Macro Sensitivity: Rolling correlation with USDRUB
    # Replaces binary regime with stock-specific macro beta sensitivity
    # Using 60 bars to allow for regime adaptation without excess noise
    macro_sensitivity = CORR(ret, usdrub, 60)
    
    # 4. Composite Signal Construction
    # Interaction of flow, efficiency, and macro-sensitivity captures alpha
    # that is both liquidity-aware and regime-conditional
    raw_signal = (obv_flow + vwap_dev) * macro_sensitivity
    
    # 5. Turnover Optimization: Increase decay window to 105 bars
    # Longer decay stabilizes the signal and reduces the annual churn
    smoothed = DECAYLINEAR(raw_signal, 105)
    
    # Cross-sectional ranking provides a normalized, stable input for the B2 book
    # ZSCORE maintains cross-sectional dispersion for the beta-neutral projection
    return ZSCORE(RANK(smoothed))