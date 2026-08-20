from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, CORR, EMA, ZSCORE, DECAYLINEAR, TS_RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Long-term Flow Proxy: Correlation of return and volume (60-bar window)
    # Captures broader institutional trend-following dynamics
    flow_long = CORR(ret, vol, 60)

    # 2. Short-term Intraday Pressure: VWAP divergence with adaptive vol-scaling
    # 20-bar EMA of range provides a more responsive volatility measure than 60-bar median
    log_range = (np.log(high / (low + 1e-9))**2) / (4 * np.log(2))
    vol_adj_fast = EMA(log_range, span=20).pow(0.5) + 1e-9
    vwap_pressure = ((close / vwap) - 1) / vol_adj_fast

    # 3. Overnight Information: Gap signal to capture sentiment shifts
    # Provides orthogonal information to flow-based intraday metrics
    gap = (open_p / close.shift(1) - 1)

    # 4. Short-term Exhaustion: 5-bar return mean reversion
    # Adds a high-frequency component to balance the institutional flow signals
    exhaustion = -TS_RANK(ret, 5)

    # 5. Composite signal construction
    # Blending components with different horizons reduces dependency on a single signal regime
    raw_signal = (flow_long * vwap_pressure) + RANK(gap) + exhaustion

    # 6. Temporal Smoothing: Apply DECAYLINEAR(20) to manage turnover
    # Shorter window creates a more agile response to market regime shifts
    smoothed = DECAYLINEAR(raw_signal, 20)

    # 7. Final cross-sectional ranking
    # ZSCORE/RANK ensures stationary distribution for beta-neutral projection
    return ZSCORE(RANK(smoothed))