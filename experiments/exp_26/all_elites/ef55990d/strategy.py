from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market primitives for cross-sectional calculation
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    close_prev = close.shift(1)
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')

    # 1. Momentum Component: 40-day decay window for trend capture
    vol_adj_ret = ret / (TS_STD(ret, 20) + 1e-9)
    vol_conviction = EMA(vol / (TS_MEAN(vol, 60) + 1e-9), 5)
    trend = DECAYLINEAR(vol_adj_ret * vol_conviction, 40)

    # 2. Reversal Component: 5-day reversal for short-term mean reversion
    reversal = -RANK(ret.rolling(5).sum())

    # 3. Overnight Gap Component: Capture micro-reversion of overnight moves
    # This introduces a specific microstructure edge
    overnight = (open_p / close_prev) - 1.0
    
    # 4. Pressure Component: VWAP divergence conditioned by Parkinson range
    parkinson = (np.log(high) - np.log(low)).pow(2).rolling(20).mean().pow(0.5)
    pressure = -((close / (vwap + 1e-9)) - 1.0) / (parkinson + 1e-9)

    # 5. Volatility Gate: Direct range-based volatility filter to scale exposure
    vol_gate = 1.0 / (1.0 + RANK(parkinson.rolling(60).mean()))

    # 6. Signal Synthesis: Combined components with weight optimization
    # Using ZSCORE for robust cross-sectional balancing
    raw_signal = (0.35 * ZSCORE(trend) + 0.25 * ZSCORE(reversal) + 0.2 * ZSCORE(overnight) + 0.2 * ZSCORE(pressure)) * vol_gate

    # 7. Smoothing: 15-day EMA to balance signal responsiveness and turnover penalty
    # Lowering the window to 15 to reduce lag and improve recency-weighted scores
    return RANK(EMA(raw_signal, 15))