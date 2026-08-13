from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, DECAYLINEAR, TS_STD, EMA, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core data for cross-sectional processing
    close = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid') # Contextual FX trend

    # 1. Abnormal Volume: Target liquidity-driven reversals instead of raw Amihud
    # Dividing by rolling mean captures volume intensity relative to recent behavior
    vol_ma = vol.rolling(60).mean() + 1e-9
    abn_vol = vol / vol_ma
    reversal_sig = -1.0 * abn_vol * np.sign(ret)

    # 2. Macro Filter: USDRUB trend as a regime switch for signal scaling
    # Captures non-momentum risk premia (FX sensitivity)
    fx_trend = (usdrub / usdrub.shift(20)) - 1.0
    regime_scalar = 1.0 + fx_trend

    # 3. Microstructure Noise: 10-day Parkinson range vol scaling
    # Using a shorter 10-day window to react to vol-regime shifts faster
    parkinson_vol = ((np.log(h / (l + 1e-9)) ** 2).rolling(10).mean()) ** 0.5 + 1e-9

    # 4. Composite Alpha: Combining volume-reversal with macro-regime scaling
    # ZSCORE standardizes cross-section before applying regime-dependent tilt
    raw_alpha = ZSCORE(reversal_sig) * regime_scalar
    
    # 5. Volatility Scaling and Smoothing
    # Dampen noise at the cross-sectional level using Parkinson vol to improve Martin ratio
    scaled_signal = raw_alpha / parkinson_vol
    
    # 6. Final Smoothing: DECAYLINEAR to balance turnover and signal decay
    # Reducing window to 10 bars to improve sensitivity and avoid the 0.99 autocorr trap
    smoothed_signal = DECAYLINEAR(scaled_signal, 10)

    # Final cross-sectional ranking ensures liquidity-weighted exposure
    return RANK(smoothed_signal)