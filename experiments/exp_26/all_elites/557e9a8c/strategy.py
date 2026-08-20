from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market primitives for cross-sectional calculation
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    value = panel['value'].unstack('secid')

    # 1. Momentum Component: 40-day decay window with volume-adj return for stability
    vol_adj_ret = ret / (TS_STD(ret, 20) + 1e-9)
    vol_conviction = EMA(vol / (TS_MEAN(vol, 60) + 1e-9), 5)
    trend = DECAYLINEAR(vol_adj_ret * vol_conviction, 40)

    # 2. Mean-Reversion Component: 5-day reversal for short-term alpha balance
    reversal = -RANK(ret.rolling(5).sum())

    # 3. Microstructure Pressure: Amihud-liquidity adjusted VWAP divergence
    # Use Amihud proxy to condition the reversion strength based on liquidity reliability
    amihud = (ret.abs() / (value + 1e-6)).rolling(60).mean()
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(20).mean().pow(0.5)
    # Divergence from VWAP weighted by liquidity quality (inverse Amihud)
    pressure = -((close / (vwap + 1e-9)) - 1.0) / (parkinson + 1e-9) * (1.0 / (1.0 + RANK(amihud)))

    # 4. Adaptive Volatility Gate: Regime-switching filter using rolling range volatility
    # This replaces the static Parkinson filter to handle market regime shifts better
    vol_regime = parkinson.rolling(60).std()
    vol_gate = 1.0 / (1.0 + RANK(vol_regime))

    # 5. Signal Synthesis: Combined components with adaptive volatility gating
    raw_signal = (0.45 * ZSCORE(trend) + 0.25 * ZSCORE(reversal) + 0.3 * ZSCORE(pressure)) * vol_gate

    # 6. Smoothing: 30-day EMA to curb excessive annual turnover and align decay dynamics
    return RANK(EMA(raw_signal, 30))