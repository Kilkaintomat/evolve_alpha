from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Macro-Regime Gate: Identify volatility of macro indicators to scale signal exposure
    fx_trend = (usdrub / usdrub.shift(60)) - 1.0
    bnt_trend = (brent / brent.shift(60)) - 1.0
    macro_gate = 1.0 / (1.0 + RANK(fx_trend.abs() + bnt_trend.abs()))

    # 2. Microstructure: Decompose overnight vs intraday performance to capture information diffusion
    overnight = np.log(open_p / close.shift(1).clip(1e-9, None))
    intraday = np.log(close / open_p.clip(1e-9, None))

    # 3. Trend Momentum: 40-day decay-weighted vol-adjusted return
    vol_adj_ret = ret / (TS_STD(ret, 20) + 1e-9)
    vol_conv = EMA(vol / (TS_MEAN(vol, 60) + 1e-9), 5)
    trend = DECAYLINEAR(vol_adj_ret * vol_conv, 40)

    # 4. Volatility Scaling: Parkinson range gate for regime filtering
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(20).mean().pow(0.5)
    vol_gate = 1.0 / (1.0 + RANK(parkinson))

    # 5. Synthesis: Balanced signal with additive macro-scaling to improve Martin ratio
    # ZSCORE keeps components comparable; macro_gate reduces exposure in volatile macro periods
    raw_signal = (0.4 * ZSCORE(trend) + 0.3 * ZSCORE(overnight) - 0.3 * ZSCORE(intraday)) * vol_gate * macro_gate

    # 6. Smoothing: 10-day EMA to reduce lag and improve responsiveness to recent market moves
    return RANK(EMA(raw_signal, 10))