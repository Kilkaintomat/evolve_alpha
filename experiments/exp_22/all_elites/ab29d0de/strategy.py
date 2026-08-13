from __future__ import annotations
import pandas as pd
from helper import RANK, DECAYLINEAR, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-sectional operations
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    v = panel['value'].unstack('secid')
    # Calculate overnight gap (Open/Close_prev) and intraday move (Close/Open)
    prev_c = c.shift(1)
    overnight = (o - prev_c) / prev_c
    intraday = (c - o) / o
    # Liquidity scaling: use value turnover to weight price moves
    # Normalizing turnover by its own moving average to find abnormal liquidity
    liq_norm = v / TS_MEAN(v, 20)
    # Combine gap and intraday signals scaled by liquidity pressure
    # We use negative correlation (reversal) for high-liquidity noise
    raw_signal = (overnight - intraday) * liq_norm
    # Apply DECAYLINEAR (20 bars) to ensure signal persistence and reduce turnover
    # This mitigates the high-frequency churn identified in lineage metrics
    smoothed_signal = DECAYLINEAR(raw_signal, 20)
    # Return the cross-sectional rank of the combined signal
    return RANK(smoothed_signal)