from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, ZSCORE, SHIFT, TS_STD, SIGNEDPOWER, SIGN, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data and prepare for computation
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    c_lag = SHIFT(c, 1)

    # 1. Microstructure: Close-to-VWAP pressure
    # Using signed power to reduce sensitivity to extreme outliers
    raw_pressure = (c - vwap) / (c + 1e-9)
    pressure = SIGNEDPOWER(ZSCORE(raw_pressure), 0.5)

    # 2. Liquidity-weighted momentum: captures institutional flow persistence
    # Reduced span to 20 to improve information decay horizon
    vw_ret = ZSCORE(EMA(ret * vol, 20) / (EMA(vol, 10) + 1e-9))

    # 3. Amihud Illiquidity Ratio proxy: |ret| / volume
    # Captures idiosyncratic liquidity anomalies that momentum alone misses
    amihud = abs(ret) / (vol + 1e-9)
    amihud_factor = ZSCORE(EMA(amihud, 20))

    # 4. Regime filter: USDRUB trend influence
    # Dampens signal when macro environment is unfavorable
    macro_trend = SIGN(usdrub - SHIFT(usdrub, 10))

    # 5. Composite signal: Combine microstructure, momentum, and liquidity
    raw_factor = (-0.3 * pressure + 0.4 * vw_ret + 0.3 * amihud_factor) * macro_trend

    # 6. Final Smoothing and Normalization
    # Smoothed with span=20 to balance persistence and responsiveness
    smoothed = EMA(raw_factor, span=20)
    return ZSCORE(smoothed)