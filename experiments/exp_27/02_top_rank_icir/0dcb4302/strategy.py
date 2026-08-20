from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, DECAYLINEAR, TS_RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for signal construction
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Short-term Mean Reversion: 5-day return reversal
    # Captures reflexive price moves that are likely to revert within the next few days
    reversal = -TS_RANK(ret, 5)

    # 2. Daily Information Gap: Overnight price jump
    # Using rank to normalize against cross-sectional volatility
    gap = RANK(open_p / close.shift(1) - 1)

    # 3. Intraday Range Dynamics: Parkinson-style volatility proxy
    # Captures intraday exhaustion/volatility risk independent of session returns
    daily_range = (np.log(high / (low + 1e-9))**2 / (4 * np.log(2)))
    vol_exhaust = RANK(daily_range.rolling(10).mean())

    # 4. Composite signal formulation
    # Combining reversal, gap, and volatility components with a lower weight on volatility
    # to ensure the signal remains centered on return anomaly identification
    raw_signal = reversal + gap - (0.5 * vol_exhaust)

    # 5. Temporal Adaptation: 15-bar decay window
    # Significantly shorter than the previous 60-bar window to reduce persistence
    # and improve the factor's ability to adapt to regime shifts.
    smoothed = DECAYLINEAR(raw_signal, 15)

    # Return the ranked cross-section for stable beta-neutral projection
    return RANK(smoothed)