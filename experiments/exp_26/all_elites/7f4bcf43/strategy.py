from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, TS_MEAN, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for daily processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    close_prev = close.shift(1)
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-Conditioning: Trend in FX to scale signal strength
    fx_trend = (usdrub / usdrub.shift(60)) - 1.0
    macro_gate = 1.0 - RANK(fx_trend.abs())

    # 2. Hybrid Trend Momentum: Faster focus to improve recency
    vol_conviction = EMA(vol / (TS_MEAN(vol, 60) + 1e-9), 5)
    trend = DECAYLINEAR(ret * vol_conviction, 60)

    # 3. Liquidity-weighted Overnight Gap: Capture sentiment shift in liquid names
    overnight_gap = (open_p / close_prev) - 1.0
    gap_signal = overnight_gap * RANK(turnover)

    # 4. Volatility Dampener: EMA-weighted Parkinson volatility
    # Captured via log range squared, smoothed with EMA to react to recent risk
    log_range = np.log(high / (low + 1e-9))
    parkinson_ema = EMA(log_range.pow(2), 60)
    vol_gate = 1.0 / (1.0 + RANK(parkinson_ema).pow(2))

    # 5. Microstructure Filter: Mean reversion scaled by liquidity factor
    micro_reversion = (close / (vwap + 1e-9)) - 1.0

    # 6. Signal Synthesis: Combined components with macro-regime scaling
    raw_signal = (0.5 * ZSCORE(trend) - 0.2 * ZSCORE(micro_reversion) + 0.3 * ZSCORE(gap_signal)) * vol_gate * macro_gate

    # 7. Final ranking with tighter EMA smoothing (3d) to improve responsiveness
    return RANK(EMA(raw_signal, 3))