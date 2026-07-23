from __future__ import annotations

import pandas as pd

from helper import RANK, DELTA, TS_MEAN, TS_STD, ZSCORE, SIGN, LOG, TS_MAX, TS_MIN


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Define tunable window parameters using fixed values for this run, to be optimized later
    obv_window_1 = 21  # Window for OBV slope delta calculation.
    obv_window_2 = 63  # Window for mean volume normalization related to OBV.
    px_std_window = 5  # Window for standard deviation of price changes for smooth sign.
    price_path_quality_window = 21  # Window for price path quality factor.
    # New tunable window for distance to high/low factor
    distance_window = 21  # Window for trailing high/low calculation.

    px = panel["adj_close"].unstack("secid")  # Adjusted close prices
    vol = panel["volume"].unstack("secid")  # Volume in shares

    # --- OBV Factor ---
    # Normalize daily price change by its standard deviation to create a smoother 'sign'
    # This replaces the hard `SIGN` function to capture more nuanced price movements.
    smooth_price_change = DELTA(px, 1) / TS_STD(px, px_std_window)

    # Calculate OBV: volume multiplied by the smooth price change, accumulated over time
    # Using fillna(0.0) for volume to handle missing data points gracefully
    obv = (smooth_price_change * vol.fillna(0.0)).cumsum()

    # Calculate the slope of OBV over a tunable window
    # Normalized by the mean volume over another tunable window to make it cross-sectionally comparable
    obv_slope = DELTA(obv, obv_window_1) / (obv_window_1 * TS_MEAN(vol, obv_window_2))

    # --- Price Path Quality Factor ---
    # Calculate the standard deviation of log-price changes over a window (volatility-adjusted price path quality)
    log_price_delta_std = TS_STD(DELTA(LOG(px), 1), price_path_quality_window)
    # Determine the sign of the price trend over the same window
    price_trend_sign = SIGN(DELTA(px, price_path_quality_window))
    # Combine volatility-adjusted quality with trend direction
    price_path_quality_factor = log_price_delta_std * price_trend_sign

    # --- Distance to High/Low Factor ---
    # Calculate the trailing high and low over a specified window
    trailing_high = TS_MAX(px, distance_window)
    trailing_low = TS_MIN(px, distance_window)
    # Calculate the midpoint of the trailing high-low range
    mid_range = (trailing_high + trailing_low) / 2
    # Calculate the range itself to normalize the distance
    price_range = trailing_high - trailing_low
    # Distance from current price to the midpoint, normalized by the range
    # Add a small epsilon to avoid division by zero for zero-range cases
    distance_to_high_low = (px - mid_range) / (price_range + 1e-9)

    # --- Factor Combination ---
    # Normalize all three factors using ZSCORE to put them on a comparable scale.
    normalized_obv_slope = ZSCORE(obv_slope)
    normalized_price_path_quality = ZSCORE(price_path_quality_factor)
    normalized_distance_to_high_low = ZSCORE(distance_to_high_low)

    # Combine the three normalized factors additively.
    # This aims to create a more robust signal by blending three distinct mechanisms.
    combined_factor = normalized_obv_slope + normalized_price_path_quality + normalized_distance_to_high_low

    # Rank the combined factor cross-sectionally: higher value indicates stronger expected performance
    return RANK(combined_factor)