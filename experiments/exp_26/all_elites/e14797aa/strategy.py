from __future__ import annotations
import pandas as pd
import numpy as np
from helper import EMA, RANK, TS_RANK, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for vector operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    c_lag = c.shift(1)

    # 1. Short-term Reversal: -TS_RANK(ret, 5) remains the strongest alpha source.
    # Increased relative priority in final composite to drive performance.
    reversal = -TS_RANK(ret, 5)

    # 2. Gap-to-Range Ratio: Identifies overnight reactions normalized by intraday stability.
    # Overnight drift relative to daily volatility range.
    gap = (o - c_lag) / (c_lag + 1e-9)
    daily_range = h - l + 1e-9
    gap_to_range = gap / daily_range

    # 3. Composite construction: Ensemble of reversal and gap dynamics.
    # ZSCORE keeps signals comparable before aggregation.
    # Reversal is weighted 2:1 against gap-to-range to prioritize microstructure mean-reversion.
    comp = (2.0 * ZSCORE(reversal)) + ZSCORE(gap_to_range)

    # 4. Signal Persistence: EMA(15) provides sufficient smoothing without the lag of EMA(60).
    # This reduces signal churn while maintaining responsiveness to recent market movements.
    smoothed = EMA(comp, 15)

    # 5. Final output: Rank across cross-section for neutral long-short book input.
    return RANK(smoothed)