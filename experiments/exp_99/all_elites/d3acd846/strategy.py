from __future__ import annotations

import pandas as pd

from helper import RANK, DELTA, TS_MEAN, TS_STD, ZSCORE


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Define tunable window parameters using fixed values for this run, to be optimized later
    obv_window = 21  # Window for OBV slope calculation. Previously fixed at 21.
    vol_window = 63  # Window for mean volume normalization. Previously fixed at 63.
    px_std_window = 5  # Window for standard deviation of price changes for smooth sign.
    vol_accel_window = 10 # Window for volume acceleration calculation, new parameter.

    px = panel["adj_close"].unstack("secid")  # Adjusted close prices
    vol = panel["volume"].unstack("secid")  # Volume in shares

    # --- OBV Slope Factor ---
    # Normalize daily price change by its standard deviation of price changes to create a smoother 'sign'
    # This replaces the hard `SIGN` function to capture more nuanced price movements and uses volatility of changes.
    smooth_price_change = DELTA(px, 1) / TS_STD(DELTA(px, 1), px_std_window)

    # Calculate OBV: volume multiplied by the smooth price change, accumulated over time
    # Using fillna(0.0) for volume to handle missing data points gracefully
    obv = (smooth_price_change * vol.fillna(0.0)).cumsum()

    # Calculate the slope of OBV over a tunable window
    # Normalized by the mean volume over another tunable window to make it cross-sectionally comparable
    obv_slope = DELTA(obv, obv_window) / (obv_window * TS_MEAN(vol, vol_window))

    # --- Volume Acceleration Factor ---
    # Calculate the rate of change of volume using DELTA over a short window.
    # This aims to capture sudden increases or decreases in trading activity, indicating interest or panic.
    vol_acceleration = DELTA(vol, vol_accel_window)

    # --- Factor Combination ---
    # Normalize both factors using ZSCORE to ensure comparable scales.
    normalized_obv_slope = ZSCORE(obv_slope)
    normalized_vol_acceleration = ZSCORE(vol_acceleration)

    # Combine the normalized factors by summing them. This creates a composite signal.
    combined_factor = normalized_obv_slope + normalized_vol_acceleration

    # Rank the combined factor cross-sectionally: higher value indicates stronger potential performance
    return RANK(combined_factor)