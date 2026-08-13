from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, TS_STD, TS_MAX, TS_MIN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core primitives for processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    close_prev = close.shift(1)
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    
    # 1. Vol-Adjusted Momentum: Using 45-day decay to match information horizon
    vol_adj_ret = ret / (TS_STD(ret, 45) + 1e-9)
    vol_conviction = EMA(vol / (TS_MEAN(vol, 45) + 1e-9), 5)
    trend = DECAYLINEAR(vol_adj_ret * vol_conviction, 45)

    # 2. Intraday Pressure: Capturing overnight gap and VWAP-reversion
    overnight_gap = (open_p / close_prev) - 1.0
    micro_reversion = (close / (vwap + 1e-9)) - 1.0
    intraday_pressure = overnight_gap - micro_reversion

    # 3. Microstructure Gate: EMA-smoothed Corwin-Schultz Spread Proxy
    log_hl = np.log((high / low).clip(1e-9, None))
    # Smooth spread to reduce sensitivity to single-day liquidity spikes
    spread = EMA((log_hl - np.log(TS_MAX(high, 2) / TS_MIN(low, 2))) / 3.0, 60)
    liquidity_gate = 1.0 / (1.0 + RANK(spread.clip(0, None)))

    # 4. Signal Synthesis: Combine normalized trend and pressure
    # ZSCORE ensures robust component integration
    raw_signal = (0.5 * ZSCORE(trend) + 0.5 * ZSCORE(intraday_pressure)) * liquidity_gate

    # 5. Smoothing: EMA(30) reduces turnover while following the 45-day trend decay
    # Aligns signal persistence with the calibrated trend window
    return RANK(EMA(raw_signal, 30))