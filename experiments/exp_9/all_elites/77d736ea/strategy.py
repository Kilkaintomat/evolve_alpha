from __future__ import annotations

import pandas as pd

from helper import RANK, DELTA, TS_MEAN, TS_STD, ZSCORE, DECAYLINEAR


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Define tunable window parameters using fixed values for this run, to be optimized later
    obv_window = 21  # Window for OBV slope calculation. Tunable parameter.
    vol_window = 63  # Window for mean volume normalization. Tunable parameter.
    px_std_window = 10  # Window for standard deviation of price changes for smooth sign. Tunable parameter.
    decay_smooth_price_change_window = 5 # Decay window for the smoothed price change, to robustify the signal.

    px = panel["adj_close"].unstack("secid")  # Adjusted close prices
    vol = panel["volume"].unstack("secid")  # Volume in shares

    # Normalize daily price change by its standard deviation to create a smoother 'sign'
    # This replaces the hard `SIGN` function to capture more nuanced price movements.
    smooth_price_change = DELTA(px, 1) / TS_STD(px, px_std_window)

    # Apply DECAYLINEAR smoothing to the `smooth_price_change` to further robustify the signal.
    # This addresses the fragility of the raw `smooth_price_change`.
    smoothed_sign_signal = DECAYLINEAR(smooth_price_change, decay_smooth_price_change_window)

    # Calculate OBV: volume multiplied by the smooth price change, accumulated over time
    # Using fillna(0.0) for volume to handle missing data points gracefully. This is a fragile point.
    obv = (smoothed_sign_signal * vol.fillna(0.0)).cumsum()

    # Calculate the slope of OBV over a tunable window
    # Normalized by the mean volume over another tunable window to make it cross-sectionally comparable
    slope = DELTA(obv, obv_window) / (obv_window * TS_MEAN(vol, vol_window))

    # Rank the slope cross-sectionally: higher slope indicates stronger accumulation
    # Apply ZSCORE after ranking to normalize the distribution and potentially improve RankIC.
    return ZSCORE(RANK(slope))