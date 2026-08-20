from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, CORR, ZSCORE, TS_RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack necessary primitives for factor calculation
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Price-Volume interplay: Capture volume-price divergence
    # Identified as a core institutional flow signal
    flow_proxy = ZSCORE(CORR(ret, vol, 40))

    # 2. VWAP Pressure: Price relative to VWAP indicates execution demand
    # Divergence between close price and VWAP serves as a proxy for intraday accumulation
    vwap_pressure = ZSCORE((close / vwap) - 1)

    # 3. Long-term trend anchor
    # Adds persistence to the factor to improve the IC decay horizon
    trend_anchor = ZSCORE(TS_RANK(close, 252))

    # 4. Composite signal: ZSCORE summation to mitigate outlier sensitivity
    # Combining flow, pressure, and trend components to ensure alpha robustness
    raw_signal = flow_proxy + vwap_pressure + 0.5 * trend_anchor

    # 5. Temporal Smoothing: Apply larger decay window to stabilize turnover
    # Increased to 60 to reduce churn and transaction cost impact
    smoothed = DECAYLINEAR(raw_signal, 60)

    # 6. Cross-sectional Ranking:
    # Ensures output fits within the long-short projection space requirement
    return RANK(smoothed)