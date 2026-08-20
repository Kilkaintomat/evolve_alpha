from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs for cross-sectional processing
    adj_close = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Abnormal Volume Liquidity Anomaly
    # Measures current volume vs 60-bar mean to isolate liquidity-driven price pressure
    vol_ma = vol.rolling(60).mean() + 1e-9
    abnormal_vol = (vol / vol_ma) - 1.0
    # Reversal signal scaled by abnormal volume to target liquidity-constrained names
    liquidity_signal = -1.0 * (ret.rolling(5).mean()) * RANK(abnormal_vol)

    # 2. Macro-Conditioned Tilt
    # Captures stock sensitivity to currency regime shifts using rolling correlation
    macro_tilt = CORR(ret, usdrub, 20)

    # 3. Microstructure: Parkinson range volatility
    # 10-day window provides faster adaptation to regime shifts than 20-day
    parkinson_vol = ((np.log(h / (l + 1e-9)) ** 2).rolling(10).mean()) ** 0.5 + 1e-9

    # 4. Integrate signals & volatility normalization
    # Use rank-based ZSCORE to prevent outliers from dominating the composite
    raw_signal = ZSCORE(liquidity_signal) + ZSCORE(macro_tilt)
    scaled_signal = raw_signal / parkinson_vol

    # 5. Final cross-sectional ranking
    # RANK ensures we focus on relative performance and limits the influence of absolute magnitudes
    return RANK(scaled_signal)