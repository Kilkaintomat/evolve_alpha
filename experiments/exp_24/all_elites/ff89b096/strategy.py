from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, REGBETA, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack inputs to wide (begin x secid)
    c = panel['adj_close'].unstack('secid')
    vol = panel['value'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    fx = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Amihud-style friction + Abnormal Turnover shock
    # Abnormal turnover captures short-term liquidity shocks instead of just baseline friction
    illiquidity = (np.log(h / (l + 1e-9))) / (vol.rolling(60).median() + 1e-9)
    abnormal_turnover = vol / (EMA(vol, 20) + 1e-9)
    liquidity_pressure = -1 * ZSCORE(illiquidity + abnormal_turnover)

    # 2. Residual Performance: Beta neutralisation
    # Captured via 60-day window for regime-consistent alpha
    beta = REGBETA(ret, mkt, 60)
    res_ret = ret - beta.shift(1) * mkt

    # 3. Path Quality: Sigmoid-based volatility filter
    # Replaces unstable linear division with a bounded sigmoid penalty
    range_vol = (np.log(h / (l + 1e-9))**2).rolling(20).mean()
    path_penalty = 1 / (1 + np.exp(ZSCORE(range_vol)))

    # 4. Signal Synthesis: Combine liquidity, alpha, and volatility filter
    raw_signal = (liquidity_pressure + ZSCORE(res_ret)) * path_penalty
    
    # 5. Macro Conditioning: FX trend influence
    # Multiplicative factor to favor regimes where FX stress is manageable
    fx_trend = (EMA(fx, 60) - EMA(fx, 20)) / (EMA(fx, 60) + 1e-9)
    conditioned_signal = raw_signal * (1.0 + fx_trend)

    # 6. Smoothing: Reduced EMA window to 15 to capture faster alpha
    # Improves signal turnover balance and reduces decay horizon
    smoothed = EMA(conditioned_signal, 15)

    # Return final cross-sectional rank
    return RANK(smoothed)