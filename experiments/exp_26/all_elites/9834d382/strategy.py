from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives for daily processing
    close = panel['close'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    brent = panel['brent'].unstack('secid')

    # 1. Momentum: 40-day decay window with volume-adj return for stability
    # vol_conviction down-weights low-volume, noisy price moves
    vol_adj_ret = ret / (TS_STD(ret, 20) + 1e-9)
    vol_conviction = EMA(vol / (TS_MEAN(vol, 60) + 1e-9), 5)
    trend = DECAYLINEAR(vol_adj_ret * vol_conviction, 40)

    # 2. Reversal component: Use DECAYLINEAR to improve alignment with decay dynamics
    # This balances against the momentum trend to reduce autocorrelation
    reversal = -RANK(DECAYLINEAR(ret, 5))

    # 3. Microstructure Pressure: Parkinson-normalized VWAP divergence
    # Parkinson range helps capture liquidity frictions better than standard volatility
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(20).mean().pow(0.5)
    pressure = -((close / (vwap + 1e-9)) - 1.0) / (parkinson + 1e-9)

    # 4. Macro-Regime Gate: Modulate based on Brent oil trend to improve consistency
    brent_change = (brent / brent.shift(60)) - 1.0
    macro_gate = 1.0 - RANK(brent_change.abs())

    # 5. Volatility Dampener: A structural filter using 60-day Parkinson range
    vol_filter = 1.0 / (1.0 + RANK(parkinson.rolling(60).mean()))

    # 6. Signal Synthesis: Combined components with regime and vol gating
    # Balancing trend, reversal, and microstructure pressure components
    raw_signal = (0.4 * ZSCORE(trend) + 0.3 * ZSCORE(reversal) + 0.3 * ZSCORE(pressure)) * vol_filter * macro_gate

    # 7. Final Smoothing: 35-bar EMA to curb excessive annual turnover and churn
    return RANK(EMA(raw_signal, 35))