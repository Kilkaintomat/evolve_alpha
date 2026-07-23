from __future__ import annotations

import pandas as pd

from helper import RANK, DELTA, TS_MEAN, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Define adaptive window periods based on common market cycles for short-term and long-term trends.
    # These will be tuned by the evolutionary harness.
    short_window = 21 # Initial guess for short-term price trend window (e.g., a month of trading days)
    long_window = 63  # Initial guess for long-term volume normalization window (e.g., three months)

    px = panel["adj_close"].unstack("secid")             # скорректированные цены
    vol = panel["volume"].unstack("secid")               # объёмы в штуках

    # Calculate a smoother price change signal instead of a sharp sign function.
    # ZSCORE normalizes the daily price change, making it more robust to outliers and magnitude differences.
    # This addresses the 'price_change_sigmoid' rigidity.
    price_change_signal = ZSCORE(DELTA(px, 1))

    # OBV: volume weighted by the normalized daily price movement, accumulated.
    # fillna(0.0) for volume is kept, as it's a standard handling for missing volume on certain days.
    obv = (price_change_signal * vol.fillna(0.0)).cumsum()

    # Calculate the OBV slope over an adaptive short_window.
    # Normalize the slope by the TS_MEAN of volume over an adaptive long_window.
    # This addresses the 'window_period_tuning' rigidity and aims to improve fitness.
    slope = DELTA(obv, short_window) / (float(short_window) * TS_MEAN(vol, long_window))

    return RANK(slope)                                   # ранг: устойчивый приток объёма в рост — наверху