from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, RANK, EMA, TS_STD, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for daily bar operations
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')

    # 1. Robust VWAP pressure: ZSCORE ensures cross-sectional consistency
    # Measures institutional price pressure relative to execution efficiency
    vol_20 = TS_STD(close, 20) + 1e-9
    vwap_pressure = ZSCORE((close / vwap) - 1) / (vol_20)

    # 2. Lead-Lag Gap Reversion: Conditioned by lagged market return
    # Captures microstructure information leakage conditioned on market diffusion
    gap = (open_p / close.shift(1)) - 1
    gap_signal = gap * mkt.shift(1)

    # 3. Liquidity/Noise Filter: Amihud illiquidity proxy
    # Uses decay-weighted mean to prioritize recent liquidity conditions
    amihud = DECAYLINEAR(ret.abs() / (turnover + 1e-9), 20)
    noise_gate = 1.0 / (amihud + 1e-9)

    # 4. Composite Alpha Mechanism
    # Interaction of microstructure, flow-conditional gaps, and liquidity
    raw_signal = (vwap_pressure + gap_signal) * RANK(noise_gate)

    # 5. Temporal Adaptive Scaling
    # Parkinson Volatility normalization (10d) as a dynamic risk-gating mechanism
    parkinson = np.sqrt(np.log(high / (low + 1e-9))**2 / (4 * np.log(2)))
    adaptive_scale = 1.0 / (ZSCORE(parkinson.rolling(10).mean()) + 1e-9)
    
    # 6. Final Smoothing: 30-day decay to improve signal responsiveness
    # Shorter window reduces lookback-drag and improves capture of residual returns
    smoothed = DECAYLINEAR(raw_signal * adaptive_scale, 30)

    return RANK(smoothed)