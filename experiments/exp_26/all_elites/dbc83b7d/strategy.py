from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, TS_STD, TS_MAX, TS_MIN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Core primitives unstacked for cross-sectional processing
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Momentum: 40-day decay window with volume-adj return for stability
    # Vol_conviction helps ignore noisy, low-volume price moves
    vol_adj_ret = ret / (TS_STD(ret, 20) + 1e-9)
    vol_conviction = EMA(vol / (TS_MEAN(vol, 60) + 1e-9), 5)
    trend = DECAYLINEAR(vol_adj_ret * vol_conviction, 40)

    # 2. Add Mean-Reversion Component: 5-day reversal to balance the slow momentum trend
    # This mitigates the high autocorrelation issue found in Parent 1 and 2
    reversal = -RANK(ret.rolling(5).sum())

    # 3. Microstructure Pressure: Parkinson-normalized VWAP divergence
    # Parkinson range as a proxy for intraday volatility captures liquidity frictions better than STD
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(20).mean().pow(0.5)
    pressure = -((close / (vwap + 1e-9)) - 1.0) / (parkinson + 1e-9)

    # 4. Volatility Dampener: A structural filter using 60-day Parkinson range
    # Penalizes high-volatility regimes to improve consistency and sortino ratio
    vol_filter = 1.0 / (1.0 + RANK(parkinson.rolling(60).mean()))

    # 5. Signal Synthesis: Combined components with volatility gating
    # Balancing trend, reversal, and microstructure pressure components
    raw_signal = (0.5 * ZSCORE(trend) + 0.3 * ZSCORE(reversal) + 0.2 * ZSCORE(pressure)) * vol_filter

    # 6. Smoothing: Increase EMA window to 30 to curb excessive annual turnover
    # Matches turnover target for slow factors while keeping signal decay consistent with IC half-life
    return RANK(EMA(raw_signal, 30))