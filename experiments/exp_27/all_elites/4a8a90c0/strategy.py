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

    # 1. Microstructure: VWAP pressure normalized by 20-day vol
    vol_20 = TS_STD(close, 20) + 1e-9
    vwap_pressure = (close / vwap - 1) / vol_20

    # 2. Overnight Gap Reversion: Conditioned by 3-day momentum shift
    gap = (open_p / close.shift(1)) - 1
    momentum_conviction = (close / close.shift(3) - 1)
    gap_signal = gap * (-1 * momentum_conviction)

    # 3. Liquidity Gate: Decay-weighted Amihud proxy to capture recent liquidity shocks
    amihud = (ret.abs() / (turnover + 1e-9))
    noise_gate = 1.0 / (DECAYLINEAR(amihud, 20) + 1e-9)

    # 4. Composite Alpha: Interaction of pressure and gap, gated by liquidity
    raw_signal = (vwap_pressure + gap_signal) * RANK(noise_gate)

    # 5. Temporal Adaptive Scaling: Parkinson Volatility normalized cross-sectionally
    parkinson = np.sqrt(np.log(high / (low + 1e-9))**2 / (4 * np.log(2)))
    adaptive_scale = 1.0 / (ZSCORE(parkinson.rolling(10).mean()) + 1e-9)
    
    # 6. Final Smoothing: EMA(40) maintains signal strength while reducing churn
    smoothed = EMA(raw_signal * adaptive_scale, 40)

    return ZSCORE(smoothed)