from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, TS_STD, TS_CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market primitives for calculation
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Trend Momentum: 60-day decay-weighted vol-adjusted return
    # Increased window to 60 days to improve information horizon and decrease turnover
    vol_adj_ret = ret / (TS_STD(ret, 60) + 1e-9)
    trend = DECAYLINEAR(vol_adj_ret, 60)

    # 2. Amihud Liquidity Shock: Captures sensitivity to funding stress
    # Measures cost of moving price; spikes often precede reversal or trend failure
    amihud = ret.abs() / (turnover + 1e-9)
    liq_shock = -(amihud / (TS_MEAN(amihud, 60) + 1e-9))

    # 3. Microstructure: Intraday VWAP pressure
    # Captures institutional order-flow imbalances
    vwap = panel['vwap'].unstack('secid')
    pressure = -((close / (vwap + 1e-9)) - 1.0)

    # 4. Volatility Gate: Adaptive 20-day Parkinson range
    # Responsive gating to match current volatility regimes and improve recency performance
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(20).mean().pow(0.5)
    vol_gate = 1.0 / (1.0 + RANK(parkinson))

    # 5. Synthesis: Blended Alpha with additive liquidity tilt
    # Weights prioritize microstructure-based features for higher signal purity
    raw_signal = (0.3 * ZSCORE(trend) + 0.4 * ZSCORE(liq_shock) + 0.3 * ZSCORE(pressure)) * vol_gate

    # 6. Smoothing: 20-day EMA to balance responsiveness and signal turnover
    # Final ranking step ensures cross-sectional consistency
    return RANK(EMA(raw_signal, 20))