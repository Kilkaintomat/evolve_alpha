from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, TS_STD, TS_MAX, TS_MIN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core primitives
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    close_prev = close.shift(1)
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    value = panel['value'].unstack('secid')
    
    # 1. Vol-Adjusted Momentum: 45-day decay
    vol_adj_ret = ret / (TS_STD(ret, 45) + 1e-9)
    vol_conviction = EMA(vol / (TS_MEAN(vol, 45) + 1e-9), 5)
    trend = DECAYLINEAR(vol_adj_ret * vol_conviction, 45)

    # 2. Intraday Pressure: Capturing overnight gap and VWAP-reversion
    overnight_gap = (open_p / close_prev) - 1.0
    micro_reversion = (close / (vwap + 1e-9)) - 1.0
    intraday_pressure = overnight_gap - micro_reversion

    # 3. Microstructure Gate: EMA-smoothed Corwin-Schultz Spread Proxy
    log_hl = np.log((high / low).clip(1e-9, None))
    spread = EMA((log_hl - np.log(TS_MAX(high, 2) / TS_MIN(low, 2))) / 3.0, 60)
    cs_gate = 1.0 / (1.0 + RANK(spread.clip(0, None)))

    # 4. Amihud Liquidity Gate: Measures price impact per ruble volume
    amihud = TS_MEAN(ret.abs() / (value + 1e-6), 60)
    amihud_gate = 1.0 / (1.0 + RANK(amihud))

    # 5. Signal Synthesis: Combine trend, pressure, and dual liquidity gates
    # Using ZSCORE for robust integration
    raw_signal = (0.4 * ZSCORE(trend) + 0.6 * ZSCORE(intraday_pressure)) * cs_gate * amihud_gate

    # 6. Smoothing: Increase EMA period to 50 to lower turnover and improve persistence
    return RANK(EMA(raw_signal, 50))