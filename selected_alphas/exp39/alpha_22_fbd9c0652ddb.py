from __future__ import annotations

import pandas as pd
import numpy as np

from helper import (
    SHIFT, TS_MEAN, TS_MAX, TS_MIN, RANK, EMA, DECAYLINEAR
)
from seed_pools.ops import SMA_CN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primary price and volume fields
    h = panel["high"].unstack("secid")
    l = panel["low"].unstack("secid")
    c = panel["close"].unstack("secid")
    v = panel["volume"].unstack("secid")

    # 1. Volume Normalization (Addressing [volume_interaction] insight)
    # Using a 20-bar (2-day) mean to calculate relative turnover spikes
    v_norm = v / TS_MEAN(v, 20)

    # 2. Volatility Range from Parent 1 (Shortened window to 10 bars)
    # Captures the range-to-volume efficiency of price movement
    vol_efficiency = ((h + l) / 2 - (SHIFT(h, 10) + SHIFT(l, 10)) / 2) * (h - l) / v_norm

    # 3. Stochastic Oscillator Component from Parent 2 (Shortened window to 20 bars)
    # Captures relative price position within the recent range
    # Using EMA for smoother decay instead of nested SMA_CN to reduce lag
    l_min = TS_MIN(l, 20)
    h_max = TS_MAX(h, 20)
    stoch_range = (c - l_min) / (h_max - l_min + 1e-6)
    
    # 4. Synthesize the two mechanisms
    # vol_efficiency acts as a weight/multiplier for the stochastic signal
    # We apply a decay linear to the raw efficiency to reduce churn
    signal_base = DECAYLINEAR(vol_efficiency, 10) * EMA(stoch_range, 10)

    # 5. Final Smoothing and Normalization
    # Final SMA_CN window reduced to 15 to balance IC and turnover
    smoothed_signal = SMA_CN(signal_base, 15, 1)

    # Apply RANK to ensure cross-sectional stability and handle outliers
    return RANK(smoothed_signal)