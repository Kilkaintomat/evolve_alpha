from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core primitives
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Vol-Adjusted Momentum: 60d decay window for institutional persistence
    vol_adj_ret = ret / (TS_STD(ret, 60) + 1e-9)
    vol_conviction = EMA(vol / (TS_MEAN(vol, 60) + 1e-9), 5)
    trend = DECAYLINEAR(vol_adj_ret * vol_conviction, 60)

    # 2. Microstructure Pressure: Gap vs VWAP-reversion scaled by Parkinson volatility
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(60).mean().pow(0.5)
    gap_signal = (open_p / close.shift(1)) - 1.0
    micro_reversion = (close / (vwap + 1e-9)) - 1.0
    intraday_pressure = (gap_signal - micro_reversion) / (parkinson + 1e-9)

    # 3. Regime Gates: Multiplicative scaling to maintain signal amplitude
    # USDRUB trend as macro dampener
    fx_trend = (usdrub / usdrub.shift(60)) - 1.0
    macro_gate = 1.0 - RANK(fx_trend.abs())

    # 4. Signal Synthesis: Combined trend and mean-reversion
    # Smoothing with 20-period EMA to reduce turnover cost
    raw_signal = (0.5 * ZSCORE(trend) + 0.5 * ZSCORE(intraday_pressure)) * macro_gate
    
    # 5. Final output: Rank the smoothed signal
    return RANK(EMA(raw_signal, 20))