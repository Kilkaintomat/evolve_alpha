from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives
    close = panel['close'].unstack('secid')
    close_prev = close.shift(1)
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Overnight Gap vs Intraday Momentum
    # Capture reversal in idiosyncratic gap and drift in intraday session
    gap = (open_p - close_prev) / (close_prev + 1e-9)
    intra = (close / open_p) - 1.0
    
    # 2. Trend Momentum: Volume-weighted return, smoothed over 120 days to reduce turnover
    vol_conviction = vol / (TS_MEAN(vol, 60) + 1e-9)
    trend = EMA(ret * vol_conviction, 120)

    # 3. Volatility Dampener: Parkinson range with non-linear power transform
    # Power of 2 increases sensitivity to high-volatility regimes
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    vol_gate = 1.0 / (1.0 + parkinson.pow(2))

    # 4. Microstructure Filter: Close-to-VWAP divergence
    micro_reversion = (close / (vwap + 1e-9)) - 1.0

    # 5. Macro Regime Gate: USDRUB 60-day trend scaling
    fx_trend = (usdrub / usdrub.shift(60)) - 1.0
    macro_mod = 1.0 - RANK(fx_trend.abs())

    # 6. Signal Synthesis
    # Additive combination with increased weighting on reversal signals (gap/intra/micro)
    # ZSCORE ensures cross-sectional stationarity before final ranking
    raw_signal = (0.4 * ZSCORE(trend) - 0.2 * ZSCORE(micro_reversion) - 0.2 * ZSCORE(gap) - 0.2 * ZSCORE(intra)) * vol_gate * macro_mod

    # 7. Final Rank output for beta-neutral execution
    return RANK(raw_signal)