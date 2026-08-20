from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, RANK, EMA, TS_STD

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

    # 2. Overnight Gap Reversion: Conditioned by market trend intensity
    # Captures sentiment/information leakage at open, scaled to market conviction
    gap = (open_p / close.shift(1)) - 1
    regime_conviction = EMA(mkt, 20)
    gap_signal = gap * (-1 * regime_conviction)

    # 3. Liquidity/Noise Filter: Amihud illiquidity proxy
    # Prioritize names where price movement is not just liquidity-driven noise
    amihud = (ret.abs() / (turnover + 1e-9)).rolling(20).mean()
    noise_gate = 1.0 / (amihud + 1e-9)

    # 4. Composite Alpha Mechanism
    # Interaction of microstructure and gap reversion, filtered by liquidity quality
    raw_signal = (vwap_pressure + gap_signal) * RANK(noise_gate)

    # 5. Temporal Adaptive Scaling
    # Parkinson Volatility normalization (10d) as a dynamic risk-gating mechanism
    parkinson = np.sqrt(np.log(high / (low + 1e-9))**2 / (4 * np.log(2)))
    adaptive_scale = 1.0 / (parkinson.rolling(10).mean() + 1e-9)
    
    # 6. Final Smoothing and Normalization
    # 40-day EMA strikes balance between churn reduction and alpha retention
    smoothed = EMA(raw_signal * adaptive_scale, 40)

    return ZSCORE(smoothed)