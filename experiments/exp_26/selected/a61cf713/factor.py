from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, TS_STD, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market primitives for calculation
    close = panel['close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid') # Contextual macro data

    # 1. Trend Momentum: 60-day decay-weighted vol-adjusted return
    vol_adj_ret = ret / (TS_STD(ret, 60) + 1e-9)
    trend = DECAYLINEAR(vol_adj_ret, 60)

    # 2. Amihud Liquidity Shock
    amihud = ret.abs() / (turnover + 1e-9)
    liq_shock = -(amihud / (TS_MEAN(amihud, 60) + 1e-9))

    # 3. Microstructure: Intraday VWAP pressure
    pressure = -((close / (vwap + 1e-9)) - 1.0)

    # 4. Regime-Switching Gate: USDRUB trend influence
    # Use the 60-day trend of USDRUB to dynamically bias the factor interaction
    usd_trend = (usdrub / usdrub.shift(60)) - 1.0
    regime_gate = RANK(usd_trend)

    # 5. Volatility Gate: Adaptive 20-day Parkinson range
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(20).mean().pow(0.5)
    vol_gate = 1.0 / (1.0 + RANK(parkinson))

    # 6. Dynamic Synthesis: Combine signals with regime-aware adaptive scaling
    # Use the regime gate to tilt the importance of trend vs microstructure components
    base_signal = (0.3 * ZSCORE(trend) + 0.4 * ZSCORE(liq_shock) + 0.3 * ZSCORE(pressure))
    raw_signal = base_signal * (1.0 + 0.5 * regime_gate) * vol_gate

    # 7. Smoothing: 5-day EMA to balance responsiveness and signal turnover
    # Shorter window improves recency, which is critical for Martin_recency and ICIR
    return RANK(EMA(raw_signal, 5))