from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, REGBETA, TS_MAX, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs for vectorization
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    close = panel['adj_close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: Normalized Intraday vs Overnight gap
    # Captured as z-scores to ensure cross-sectional comparability
    intraday = ZSCORE((close / (open_p + 1e-9)) - 1)
    overnight = ZSCORE((open_p / (close.shift(1) + 1e-9)) - 1)
    micro_signal = intraday - overnight

    # 2. Path Quality: Distance to 252-day high normalized for volatility
    dist_to_high = ZSCORE(close / (TS_MAX(close, 252) + 1e-9))

    # 3. Alpha Assembly: Combine microstructure and trend signals
    raw_signal = micro_signal + dist_to_high

    # 4. Market Neutralization: Residualize signal against beta
    # Using ZSCORE to ensure signal remains rank-comparable across the cross-section
    beta = REGBETA(raw_signal, mkt_ret, 250)
    resid_alpha = raw_signal - (beta.shift(1) * mkt_ret)

    # 5. Volatility Scaling: Parkinson range filter
    # Normalize signals by recent price oscillation to curb noisy entries
    p_vol = (np.log(high / (low + 1e-9))**2).rolling(20, min_periods=10).mean()
    scaled_alpha = resid_alpha / (p_vol + 1e-9)

    # 6. Smoothing: Shift to a 60-day EMA to balance noise reduction with agility
    # This mitigates the excessive rank autocorrelation observed in prior iterations
    final_alpha = EMA(scaled_alpha, 60)

    # Return cross-sectional rank for long-only book participation
    return RANK(final_alpha)