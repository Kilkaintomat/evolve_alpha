from __future__ import annotations
import pandas as pd
from helper import EMA, TS_MAX, TS_MIN, RANK, TS_STD, DECAYLINEAR, TS_MEAN, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core data for cross-sectional processing
    h = panel['high'].unstack('secid')
    lo = panel['low'].unstack('secid')
    c = panel['close'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Price-Range Oscillator: Standardized relative positioning
    range_val = TS_MAX(h, 30) - TS_MIN(lo, 30)
    oscillator = (c - TS_MIN(lo, 30)) / (range_val + 1e-8)

    # 2. Microstructure Component: VWAP-close deviation to capture liquidity pressure
    # Positive values suggest price is trading at a premium to volume-weighted average
    vwap_spread = (c - vwap) / (vwap + 1e-8)

    # 3. Macro-adaptivity: USDRUB trend to condition the oscillator
    macro_trend = TS_MEAN(DELTA(usdrub, 1), 20)

    # 4. Abnormal volume interaction: relative liquidity shock detection
    vol_ma = v.rolling(60, min_periods=30).mean()
    abnormal_vol = v / (vol_ma + 1e-8)
    
    # Combine dynamics: Oscillator * Macro * Microstructure * Volume confirmation
    vol_adj = TS_STD(ret, 20)
    raw_signal = (oscillator * macro_trend * vwap_spread * abnormal_vol) / (vol_adj + 1e-8)

    # 5. Volatility-adjusted smoothing (60-day) to prioritize recent signals
    smoothed = DECAYLINEAR(raw_signal, 60)
    
    # RANK ensures cross-sectional robustness and well-behaved distribution
    return RANK(smoothed)