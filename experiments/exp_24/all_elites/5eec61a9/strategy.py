from __future__ import annotations
import pandas as pd
import numpy as np
from helper import SHIFT, TS_STD, RANK, EMA, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core inputs
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    c = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure: Parkinson Range to proxy volatility/discovery pressure
    # ln(H/L)^2 is a more robust estimator than (h-l)/v
    parkinson = np.log(h / (l + 1e-9)) ** 2
    parkinson_signal = parkinson.rolling(20).mean()

    # 2. Amihud Liquidity Factor: Normalize by value to penalize illiquid names
    amihud = (ret.abs() / (val + 1e-6)).rolling(60).mean()
    liq_penalty = 1.0 / (1.0 + RANK(amihud))

    # 3. Macro Regime Filter: Multi-scale trend to capture FX regimes
    # Averaging multiple scales reduces rigid look-back dependence
    usdrub_trend = (usdrub - usdrub.shift(20)) / (usdrub.rolling(20).std() + 1e-6)
    usdrub_trend += (usdrub - usdrub.shift(60)) / (usdrub.rolling(60).std() + 1e-6)
    usdrub_trend += (usdrub - usdrub.shift(120)) / (usdrub.rolling(120).std() + 1e-6)
    
    # 4. Liquidity Shock adjustment: Median turnover normalized
    med_turnover = turnover.rolling(60).median()
    liq_adj = med_turnover / (turnover + 1e-6)

    # 5. Assembly: Combine volatility range, liquidity, and multi-scale macro
    vol_adj = TS_STD(c, 20)
    scaled_signal = (parkinson_signal / (vol_adj + 1e-6)) * liq_adj * (1.0 + 0.05 * usdrub_trend) * liq_penalty
    
    # Volatility normalization for stationarity
    signal_vol = TS_STD(scaled_signal, 60)
    norm_signal = scaled_signal / (signal_vol + 1e-6)

    # 6. Smoothing: Multi-layered smoothing to strictly control annual turnover
    # EMA + DECAYLINEAR ensures persistence and lower churn
    ranked = RANK(norm_signal)
    ema_signal = EMA(ranked, 300)
    return DECAYLINEAR(ema_signal, 200)