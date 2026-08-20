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
    ruonia = panel['ruonia'].unstack('secid')

    # 1. Volatility-Adjusted Momentum: 45-day decay window for reliable trend persistence
    vol_adj_ret = ret / (TS_STD(ret, 45) + 1e-9)
    vol_conviction = EMA(vol / (TS_MEAN(vol, 60) + 1e-9), 5)
    trend = DECAYLINEAR(vol_adj_ret * vol_conviction, 45)

    # 2. Microstructure Pressure: Gap vs VWAP-reversion, scaled by Parkinson Range volatility
    overnight_gap = (open_p / close_prev) - 1.0
    micro_reversion = (close / (vwap + 1e-9)) - 1.0
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    vol_dampener = 1.0 / (1.0 + ZSCORE(parkinson).clip(0, None))
    intraday_pressure = (overnight_gap - micro_reversion) * vol_dampener

    # 3. Macro-Conditioning: RUONIA trend filter to differentiate from pure momentum
    ruonia_trend = ruonia - TS_MEAN(ruonia, 60)
    macro_tilt = 1.0 + RANK(ruonia_trend)

    # 4. Liquidity Gate: EMA-smoothed spread proxy for execution robustness
    log_hl = np.log((high / low).clip(1e-9, None))
    spread = EMA((log_hl - np.log(TS_MAX(high, 2) / TS_MIN(low, 2))) / 3.0, 60)
    liquidity_gate = 1.0 / (1.0 + RANK(spread.clip(0, None)))

    # 5. Signal Synthesis: Combine normalized components with volatility dampening and macro-tilt
    raw_signal = (0.5 * ZSCORE(trend) + 0.5 * ZSCORE(intraday_pressure)) * liquidity_gate * macro_tilt

    # 6. Smoothing: 20-day EMA to reduce churn and align with the trend horizon
    return RANK(EMA(raw_signal, 20))