from __future__ import annotations

import pandas as pd
import numpy as np
from helper import SHIFT, TS_MEAN, TS_MAX, TS_MIN, DECAYLINEAR, RANK
from seed_pools.ops import SMA_CN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract unstacked raw features
    c = panel["close"].unstack("secid")
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    v = panel["volume"].unstack("secid")
    
    # 1. Normalize volume to detect relative activity rather than absolute turnover
    # Using a 20-bar window (2 trading days) for local normalization
    rel_vol = v / TS_MEAN(v, 20)
    
    # 2. Capture the Intraday Range Momentum from Parent 1
    # Shorten shift from 10 to 5 bars to be more reactive to recent shifts
    range_momentum = ((h + l) / 2 - (SHIFT(h, 5) + SHIFT(l, 5)) / 2) * (h - l)
    
    # 3. Combine with Stochastic Oscillator Logic from Parent 2
    # Shorten window from 90 to 15 bars to capture hourly cycles
    stoch = (c - TS_MIN(l, 15)) / (TS_MAX(h, 15) - TS_MIN(l, 15) + 1e-6)
    
    # 4. Integrate components: Momentum scaled by relative volume interaction
    # Dividing by relative volume acts as a contrarian filter on high-volume moves
    raw_signal = (range_momentum / rel_vol) * stoch
    
    # 5. Apply linear smoothing to reduce turnover churn
    # DECAYLINEAR provides a better decay profile for hourly data than SMA_CN
    smoothed_signal = DECAYLINEAR(raw_signal, 10)
    
    # 6. Final cross-sectional normalization to ensure stable portfolio weights
    return RANK(smoothed_signal)