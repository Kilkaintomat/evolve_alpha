from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_MEAN, EMA, RSQUARE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    close_prev = close.shift(1)
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Decomposition: Overnight Gap vs Intraday Return
    # Differentiating based on microstructure behavior to reduce style crowding
    overnight_gap = (open_p / close_prev) - 1.0
    intraday_ret = (close / open_p) - 1.0
    vol_norm = vol / (EMA(vol, 60) + 1e-9)
    
    # 2. Path Quality: R^2 of the price trend as a persistence/consistency gate
    # Filters out noisy assets where the trend is erratic, improving stability
    trend_q = RSQUARE_T(close, 60)
    
    # 3. Trend Momentum: 252-day DECAYLINEAR for high signal persistence
    trend = DECAYLINEAR(ret * vol_norm, 252)

    # 4. Regime Gates
    # Parkinson proxy via high/low not available; using rolling volatility of returns as proxy
    vol_gate = 1.0 / (1.0 + RANK(EMA(ret.abs(), 60)))
    liq_regime = EMA(turnover, 60) / (EMA(turnover, 252) + 1e-9)
    
    # 5. Signal Synthesis: Combine components with path-quality gating
    # RANK ensures robustness against cross-sectional outliers; trend_q penalizes low-consistency names
    raw_signal = (RANK(trend) + 0.3 * RANK(intraday_ret * vol_norm)) * vol_gate * RANK(liq_regime) * trend_q

    # Return final ranked output
    return RANK(raw_signal)