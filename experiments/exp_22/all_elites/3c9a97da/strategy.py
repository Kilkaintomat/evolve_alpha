from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, RANK, SIGNEDPOWER, TS_MEAN, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core data components
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Overnight Gap Reversal component
    gap = (o - c.shift(1)) / c.shift(1)
    gap_signal = -RANK(gap)

    # 2. Dynamic Microstructure: Amihud liquidity proxy
    # Replaces saturated RSQUARE_T signal with microstructure friction
    amihud = np.abs(ret) / (v * c + 1e-9)
    liq_signal = -RANK(amihud)

    # 3. Adaptive Parkinson Volatility: Shifted weights towards shorter EMA
    # Increased 5-day weight to 0.7 for better recency-responsiveness
    parkinson = (np.log(h / l) ** 2) / (4.0 * np.log(2.0))
    vol_adaptive = (0.3 * EMA(parkinson, 20) + 0.7 * EMA(parkinson, 5))
    vol_scaling = 1.0 / (vol_adaptive.replace(0.0, np.nan) ** 0.5 + 1e-9)

    # 4. Microstructure pressure
    liq_pressure = SIGNEDPOWER((vw / c) - 1.0, 1.0)

    # 5. Rank-normalized Liquidity scaling
    # Prevents outliers from skewing the cross-section
    liq_adj = RANK(v / TS_MEAN(v, 20))

    # 6. Composite Alpha
    # Blends gap reversal, Amihud friction, and VWAP pressure
    raw_signal = (0.4 * liq_signal + 0.3 * gap_signal - 0.3 * RANK(liq_pressure)) * vol_scaling * liq_adj

    # 7. Smoothing to stabilize factor_autocorr_raw
    # Reduced EMA window from 10 to 5 to improve recency-weighted metrics
    return ZSCORE(EMA(raw_signal, 5))