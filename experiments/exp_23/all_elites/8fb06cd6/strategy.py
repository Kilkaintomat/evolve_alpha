from __future__ import annotations
import pandas as pd
import numpy as np
from helper import TS_MEAN, TS_STD, SHIFT, DECAYLINEAR, REGBETA, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing, volume, and macro data for signal construction
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    usd = panel['usdrub'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # Calculate directional trend (40-day window) to capture momentum
    up = (c > SHIFT(c, 1)).astype(float)
    dn = (c < SHIFT(c, 1)).astype(float)
    direction = TS_MEAN(up, 40) - TS_MEAN(dn, 40)

    # Liquidity flow: use volume relative to 40-day mean to weight trends
    v_rel = v / TS_MEAN(v, 40)
    
    # Cross-sectional macro sensitivity: isolate USDRUB beta to filter signals
    usd_delta = (usd - SHIFT(usd, 20)) / SHIFT(usd, 20)
    macro_beta = REGBETA(c.pct_change(), usd_delta.reindex(c.index, method='ffill'), 60)
    
    # Combine components: directional momentum filtered by liquidity and macro beta
    raw_signal = direction * v_rel * macro_beta

    # Volatility scaling: use 60-day window to provide stable regime adaptation
    vol_scale = TS_STD(ret, 60)
    scaled_signal = raw_signal / (vol_scale + 1e-6)

    # Decay regularization: reduce turnover and churn by smoothing the final ranking
    # This forces the signal to persist over days, reducing the turnover regularizer penalty
    smoothed_signal = DECAYLINEAR(scaled_signal, 20)

    # Final cross-sectional rank allows beta-neutral interpretation by the harness
    return RANK(smoothed_signal)