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
    usdrub = panel['usdrub'].unstack('secid')
    c = panel['close'].unstack('secid')

    # 1. Parkinson Volatility Filter: Filter out high-noise, low-alpha regimes
    # Uses the high/low range to estimate realized volatility for conditioning
    log_hl = np.log(h / l)**2
    parkinson_vol = np.sqrt(log_hl.rolling(20).mean() / (4 * np.log(2)))
    vol_gate = 1.0 / (1.0 + parkinson_vol) # Inverse vol weighting

    # 2. Multi-scale Corwin-Schultz spread proxy to stabilize liquidity friction
    def get_spread(win):
        ratio = (np.log(h / l))**2
        beta = ratio.rolling(2).max().rolling(win).mean()
        gamma = (np.log(h.rolling(2).max() / l.rolling(2).min()))**2
        return (np.sqrt(8 * beta) - np.sqrt(beta)) / (3 - 2 * np.sqrt(2)) - np.sqrt(gamma.clip(0) / (3 - 2 * np.sqrt(2)))

    # Spread as a proxy for transaction cost/friction
    spread = 0.5 * get_spread(5) + 0.5 * get_spread(20)

    # 3. Overnight liquidity gap: captures information diffusion gaps
    gap = (o - prev_c) / (prev_c + 1e-9)
    
    # 4. Macro Filter: USDRUB trend for regime identification
    fx_trend = (usdrub / usdrub.shift(20)) - 1
    macro_bias = np.tanh(fx_trend * 10)

    # 5. Alpha synthesis: Spread friction filtered by gap, macro, and vol-gate
    raw_signal = - (gap * spread * macro_bias * vol_gate)

    # 6. Smoothing: Increase EMA window to 40d to capture persistent anomalies
    # Larger window reduces turnover regularizer impact while keeping signal persistent
    smoothed = EMA(raw_signal, 40)

    # 7. Final RANKing to enforce distribution stationarity
    return RANK(smoothed)