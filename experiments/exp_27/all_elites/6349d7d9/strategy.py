from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, RANK, EMA, TS_STD, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: VWAP pressure normalized by volatility
    # Measures institutional price pressure relative to execution efficiency
    vol_20 = TS_STD(close, 20) + 1e-9
    vwap_pressure = (close / vwap - 1) / vol_20

    # 2. Overnight Gap Reversion with Lead-Lag interaction
    # Captures information leakage at open, conditioned by lagged market returns to proxy diffusion
    gap = (open_p / close.shift(1)) - 1
    lead_lag_conviction = mkt.shift(1) 
    gap_signal = gap * (-1 * lead_lag_conviction)

    # 3. Liquidity/Noise Filter: Amihud illiquidity proxy
    # Use decay-weighted mean to prioritize recent liquidity conditions
    amihud = DECAYLINEAR(ret.abs() / (turnover + 1e-9), 20)
    noise_gate = 1.0 / (amihud + 1e-9)

    # 4. Composite Alpha Mechanism
    # Interaction of microstructure and lead-lag gap reversion, filtered by liquidity quality
    raw_signal = (vwap_pressure + gap_signal) * RANK(noise_gate)

    # 5. Temporal Adaptive Scaling
    # Parkinson Volatility normalization (30d) as a dynamic, stable risk-gating mechanism
    parkinson = np.sqrt(np.log(high / (low + 1e-9))**2 / (4 * np.log(2)))
    adaptive_scale = 1.0 / (ZSCORE(parkinson.rolling(30).mean()) + 1e-9)
    
    # 6. Final Smoothing and Normalization
    # DECAYLINEAR(30) window reduces persistence to improve sensitivity to short-term residuals
    smoothed = DECAYLINEAR(raw_signal * adaptive_scale, 30)

    return RANK(smoothed)