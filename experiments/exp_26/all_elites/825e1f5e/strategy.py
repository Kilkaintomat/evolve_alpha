from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for vector operations
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    o = panel['open'].unstack('secid')
    prev_c = panel['close'].unstack('secid').shift(1)
    v = panel['volume'].unstack('secid')
    val = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    c = panel['close'].unstack('secid')

    # 1. Multi-scale Corwin-Schultz spread proxy for liquidity friction
    def get_spread(win):
        ratio = (np.log(h / l))**2
        beta = ratio.rolling(2).max().rolling(win).mean()
        gamma = (np.log(h.rolling(2).max() / l.rolling(2).min()))**2
        return (np.sqrt(8 * beta) - np.sqrt(beta)) / (3 - 2 * np.sqrt(2)) - np.sqrt(gamma.clip(0) / (3 - 2 * np.sqrt(2)))

    spread = 0.5 * get_spread(5) + 0.5 * get_spread(20)

    # 2. Amihud illiquidity metric to capture price impact relative to volume
    amihud = (ret.abs() / val).rolling(20).mean()

    # 3. Overnight liquidity gap
    gap = (o - prev_c) / (c + 1e-9)
    
    # 4. Macro Filter: USDRUB trend condition
    fx_trend = (usdrub / usdrub.shift(20)) - 1
    macro_bias = np.tanh(fx_trend * 10)

    # 5. Alpha synthesis: Combining spread friction and Amihud impact
    # The factor uses liquidity measures as a conditioning signal for the gap anomaly
    raw_signal = - (gap * (spread + amihud) * macro_bias)

    # 6. Smoothing: 45d EMA to reduce turnover and focus on persistent liquidity anomalies
    smoothed = EMA(raw_signal, 45)

    # 7. Cross-sectional RANK to enforce distribution stationarity
    return RANK(smoothed)