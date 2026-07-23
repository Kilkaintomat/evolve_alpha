from __future__ import annotations

import pandas as pd

from helper import RANK, DELTA, TS_MEAN, TS_STD


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Define tunable window parameters using fixed values for this run, to be optimized later
    obv_window = 21  # Window for OBV slope calculation. Previously fixed at 21.
    vol_window = 63  # Window for mean volume normalization for OBV slope.
    px_std_window = 5 # Window for standard deviation of price changes for smooth sign.

    # New tunable parameters for volume strength component
    vol_strength_short_window = 20 # Short window for volume strength MA
    vol_strength_long_window = 60  # Long window for volume strength MA

    px = panel["adj_close"].unstack("secid")             # Adjusted close prices
    vol = panel["volume"].unstack("secid")               # Volume in shares

    # --- OBV Component ---
    # Normalize daily price change by its standard deviation to create a smoother 'sign'
    # This replaces the hard `SIGN` function to capture more nuanced price movements.
    smooth_price_change = DELTA(px, 1) / TS_STD(px, px_std_window)

    # Calculate OBV: volume multiplied by the smooth price change, accumulated over time
    # Using fillna(0.0) for volume to handle missing data points gracefully
    obv = (smooth_price_change * vol.fillna(0.0)).cumsum()

    # Calculate the slope of OBV over a tunable window
    # Normalized by the mean volume over another tunable window to make it cross-sectionally comparable
    obv_slope = DELTA(obv, obv_window) / (obv_window * TS_MEAN(vol, vol_window))

    # Rank the OBV slope cross-sectionally: higher slope indicates stronger accumulation
    ranked_obv_slope = RANK(obv_slope)

    # --- Volume Strength Component ---
    # Calculate short-term and long-term moving averages of volume
    vol_ma_short = TS_MEAN(vol, vol_strength_short_window)
    vol_ma_long = TS_MEAN(vol, vol_strength_long_window)

    # Calculate volume strength as the ratio of short-term to long-term MA
    # Add a small epsilon to avoid division by zero, especially for very low volume periods
    # This signal captures relative volume acceleration/deceleration
    volume_strength = vol_ma_short / (vol_ma_long + 1e-6)

    # Rank the volume strength cross-sectionally
    ranked_volume_strength = RANK(volume_strength)

    # --- Blended Factor ---
    # Combine the two ranked signals. Equal weighting aims to capture diverse alpha sources.
    # This addresses the 'new_mechanism_exploration' insight by blending two weak mechanisms.
    # The 'rank_ic_performance' insight is addressed by creating a potentially stronger combined signal.
    blended_factor = ranked_obv_slope + ranked_volume_strength

    # Normalize the blended factor by the number of components (2) for a consistent scale
    return blended_factor / 2.0