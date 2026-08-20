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
    usdrub = panel['usdrub'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Faster Vol-Adjusted Momentum: 45-day horizon
    vol_adj_ret = ret / (TS_STD(ret, 45) + 1e-9)
    vol_conviction = EMA(vol / (TS_MEAN(vol, 45) + 1e-9), 5)
    trend = DECAYLINEAR(vol_adj_ret * vol_conviction, 45)

    # 2. Intraday-Overnight Microstructure Inefficiency
    # Capture reversal between overnight gap and intraday drift
    overnight_gap = (open_p / close_prev) - 1.0
    intraday_drift = (close / open_p) - 1.0
    gap_reversal = overnight_gap - intraday_drift

    # 3. Liquidity Friction Gate: EMA-smoothed Corwin-Schultz Spread
    log_hl = np.log((high / low).clip(1e-9, None))
    spread = EMA((log_hl - np.log(TS_MAX(high, 2) / TS_MIN(low, 2))) / 3.0, 60)
    liquidity_gate = 1.0 / (1.0 + RANK(spread.clip(0, None)))

    # 4. Regime Modulator: Dampen signals during high macro volatility
    fx_trend = (usdrub / usdrub.shift(60)) - 1.0
    brent_trend = (brent / brent.shift(60)) - 1.0
    macro_gate = 1.0 - RANK(fx_trend.abs() + brent_trend.abs())

    # 5. Signal Synthesis: Combine momentum and microstructure anomaly
    # ZSCORE components to normalize before weighting
    raw_signal = (0.4 * ZSCORE(trend) + 0.6 * ZSCORE(gap_reversal)) * liquidity_gate * macro_gate

    # 6. Smoothing: 20-bar EMA to maintain turnover efficiency and signal persistence
    return RANK(EMA(raw_signal, 20))